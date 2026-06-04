"""事故模拟推演业务逻辑服务 (Simulation Service)"""
import uuid
import time
import asyncio
import logging
from typing import Dict, Any, List
from app.models import SimulationRequest, SimulationResult, AccidentType
from app.engine.fire import pool_fire, jet_fire
from app.engine.explosion import vce_tnt, bleve
from app.engine.gas_dispersion import gaussian_dispersion, heavy_gas_dispersion, is_heavy_gas, leak_rate
from app.engine.nuclear import nuclear_blast
from app.engine.consequence import get_chemical, consequence_severity

log = logging.getLogger(__name__)

def _estimate_toxic_radius(field, idlh_ppm):
    for item in field:
        conc = item.get("centerline_concentration_mg", item.get("concentration_mg", 0))
        if conc < idlh_ppm * 3:  # 大致换算
            return item["x"]
    return 500

def _estimate_lfl_radius(field, lfl_pct):
    target = lfl_pct * 10000  # 粗略换算到mg/m³量级
    for item in field:
        conc = item.get("centerline_concentration_mg", 0)
        if conc < target:
            return item["x"]
    return 300

def _effective_release_mass(inventory_mass, leak_rate_kg_s, duration_s):
    """按库存量与泄漏持续时间共同约束有效释放质量"""
    released = max(leak_rate_kg_s, 0) * max(duration_s, 0)
    return max(1.0, min(float(inventory_mass), released if released > 0 else float(inventory_mass)))

def _build_environment_factors(req: SimulationRequest):
    """构建环境修正因子，基于真实的物理模型"""
    humidity_factor = 1.0 - min(max(req.humidity, 0), 100) / 800.0
    cloud_factor = 1.0 - min(max(req.cloud_cover, 0), 100) / 600.0
    rain_factor = 1.0 - min(max(req.precipitation, 0), 200) / 400.0
    
    weather_map = {
        "sunny": 1.00,      
        "cloudy": 0.96,     
        "rainy": 0.90,      
        "windy": 1.05,      
        "foggy": 0.88,      
        "snow": 0.85,       
    }
    weather_factor = weather_map.get(req.weather_condition, 1.0)
    
    terrain_map = {
        "urban": 0.92,      
        "suburban": 0.97,   
        "mountain": 0.82,   
        "coastal": 1.08,    
        "valley": 1.12,     
        "plain": 1.05,      
        "forest": 0.86,     
        "industrial": 0.95, 
    }
    terrain_factor = terrain_map.get(req.terrain_type, 1.0)
    roughness_factor = max(0.75, min(1.2, 1.05 - 0.08 * (req.surface_roughness - 0.5)))
    slope_factor = max(0.8, min(1.15, 1.0 - 0.003 * req.terrain_slope))
    
    thermal = max(0.7, min(1.15, humidity_factor * cloud_factor * rain_factor * slope_factor))
    blast = max(0.8, min(1.2, terrain_factor * slope_factor))
    dispersion = max(0.75, min(1.3, terrain_factor / max(roughness_factor, 0.75)))
    release = max(0.8, min(1.2, slope_factor * terrain_factor))
    wind_speed_factor = max(0.75, min(1.25, 1.0 / max(terrain_factor, 0.8)))
    nuclear = max(0.8, min(1.25, blast * thermal))
    
    return {
        "thermal_radius_factor": thermal,
        "blast_radius_factor": blast,
        "dispersion_radius_factor": dispersion,
        "release_rate_factor": release,
        "wind_speed_factor": wind_speed_factor,
        "nuclear_radius_factor": nuclear,
        "weather_factor": weather_factor,
        "humidity_factor": humidity_factor,
        "cloud_factor": cloud_factor,
        "rain_factor": rain_factor,
        "terrain_factor": terrain_factor,
        "roughness_factor": roughness_factor,
        "slope_factor": slope_factor,
    }

def _apply_radius_factor(result: SimulationResult, factor: float):
    result.death_radius = round(result.death_radius * factor, 1)
    result.serious_injury_radius = round(result.serious_injury_radius * factor, 1)
    result.minor_injury_radius = round(result.minor_injury_radius * factor, 1)
    result.property_damage_radius = round(result.property_damage_radius * factor, 1)

def _build_risk_zones(result: SimulationResult):
    zones = []
    if result.death_radius > 0:
        zones.append({"label": "死亡区", "radius": result.death_radius, "color": "#ff0000", "opacity": 0.35, "shape": "ellipse"})
    if result.serious_injury_radius > 0:
        zones.append({"label": "重伤区", "radius": result.serious_injury_radius, "color": "#ff6600", "opacity": 0.25, "shape": "ellipse"})
    if result.minor_injury_radius > 0:
        zones.append({"label": "轻伤区", "radius": result.minor_injury_radius, "color": "#ffcc00", "opacity": 0.18, "shape": "ellipse"})
    if result.property_damage_radius > 0:
        zones.append({"label": "财产损失区", "radius": result.property_damage_radius, "color": "#00aaff", "opacity": 0.12, "shape": "ellipse"})
    if result.fallout_radius and result.fallout_radius > 0:
        zones.append({"label": "沉降影响区", "radius": result.fallout_radius, "color": "#b84dff", "opacity": 0.08, "shape": "ellipse"})
    return zones

def _build_timeline(req: SimulationRequest, result: SimulationResult):
    frames = []
    total = min(req.duration, 300)
    steps = min(total, 120)

    if result.accident_type in ("heavy_gas", "light_gas"):
        spread_max = float(result.minor_injury_radius or result.death_radius or 300)
        smoke_max = 8.0
    elif result.accident_type == "flash_fire":
        spread_max = float(result.death_radius or 200)
        smoke_max = 5.0
    elif result.accident_type in ("vce",):
        spread_max = float(result.death_radius or 80)
        smoke_max = 3.0
    else:
        spread_max = float(result.death_radius or 50)
        smoke_max = float(result.flame_height or 20)

    for i in range(steps):
        t = i * total / steps
        progress = min(t / (total * 0.3), 1.0)
        frames.append({
            "t": round(t, 1),
            "fire_intensity": round(min(progress * 1.2, 1.0), 2),
            "smoke_height": round(progress * smoke_max, 1),
            "spread_radius": round(progress * spread_max, 1),
            "spread_radius_max": round(spread_max, 1),
            "smoke_height_max": round(smoke_max, 1),
            "risk_level": "critical" if progress > 0.7 else ("high" if progress > 0.3 else "medium"),
        })
    return frames

class SimulationService:
    def __init__(self):
        self._tasks: Dict[str, Any] = {}
        self._history: Dict[str, Any] = {}

    def submit_simulation(self, req: SimulationRequest) -> str:
        task_id = str(uuid.uuid4())[:8]
        self._tasks[task_id] = {"id": task_id, "status": "pending", "time": time.time(), "request": req.dict()}
        asyncio.create_task(self._run_simulation_task(task_id, req))
        return task_id

    def get_task_status(self, task_id: str) -> dict:
        if task_id not in self._tasks:
            return None
        task_data = self._tasks[task_id]
        if task_data["status"] == "completed":
            return {"status": "completed", "result": task_data["result"]}
        elif task_data["status"] == "failed":
            return {"status": "failed", "error": task_data["error"]}
        else:
            return {"status": task_data["status"]}

    def get_history(self) -> List[Any]:
        return list(self._history.values())[-20:]

    async def _run_simulation_task(self, task_id: str, req: SimulationRequest):
        try:
            self._tasks[task_id]["status"] = "running"
            chem = get_chemical(req.chemical)
            result = SimulationResult(accident_type=req.accident_type.value, chemical=req.chemical)
            liquid_release_rate = leak_rate(req.tank_pressure, req.ambient_pressure, max(chem.get("density_liquid", 1), 1), req.leak_diameter)
            effective_mass = _effective_release_mass(req.leak_mass, liquid_release_rate, req.duration)
            met = _build_environment_factors(req)

            await asyncio.sleep(2)  # 模拟长时间计算延迟

            if req.accident_type == AccidentType.POOL_FIRE:
                r = pool_fire(
                    mass_kg=effective_mass,
                    liquid_density=chem["density_liquid"],
                    burn_rate=chem["burn_rate"],
                    combustion_heat=chem["combustion_heat"],
                    ground_type=req.ground_type,
                )
                result.pool_diameter = r["pool_diameter"]
                result.flame_height = r["flame_height"]
                result.heat_flux_at_distances = r["heat_flux_at_distances"]
                result.death_radius = r["death_radius"]
                result.serious_injury_radius = r["serious_injury_radius"]
                result.minor_injury_radius = r["minor_injury_radius"]
                result.property_damage_radius = r["property_damage_radius"]
                _apply_radius_factor(result, met["thermal_radius_factor"])

            elif req.accident_type == AccidentType.JET_FIRE:
                Q = liquid_release_rate
                r = jet_fire(combustion_heat=chem["combustion_heat"], mass_flow_rate=max(Q, 0.1))
                result.flame_length = r["flame_length"]
                result.heat_flux_at_distances = r["heat_flux_at_distances"]
                result.death_radius = r["death_radius"]
                result.serious_injury_radius = r["serious_injury_radius"]
                result.minor_injury_radius = r["minor_injury_radius"]
                result.property_damage_radius = result.minor_injury_radius * 1.8
                _apply_radius_factor(result, met["thermal_radius_factor"])

            elif req.accident_type == AccidentType.VCE:
                r = vce_tnt(mass_kg=effective_mass, combustion_heat=chem["combustion_heat"])
                result.overpressure_at_distances = r["overpressure_at_distances"]
                result.tnt_equivalent_kg = r["tnt_equivalent_kg"]
                result.death_radius = r["death_radius"]
                result.serious_injury_radius = r["serious_injury_radius"]
                result.minor_injury_radius = r["minor_injury_radius"]
                result.property_damage_radius = r["property_damage_radius"]

            elif req.accident_type == AccidentType.BLEVE:
                r = bleve(mass_kg=effective_mass, combustion_heat=chem["combustion_heat"],
                          liquid_density=chem["density_liquid"])
                result.fireball_diameter = r["fireball_diameter"]
                result.flame_height = r["fireball_center_height"]
                result.heat_flux_at_distances = r["heat_flux_at_distances"]
                result.death_radius = r["death_radius"]
                result.serious_injury_radius = r["serious_injury_radius"]
                result.minor_injury_radius = r["minor_injury_radius"]
                result.property_damage_radius = result.minor_injury_radius * 2.0
                _apply_radius_factor(result, met["thermal_radius_factor"])

            elif req.accident_type in (AccidentType.HEAVY_GAS, AccidentType.LIGHT_GAS):
                Q = liquid_release_rate * met["release_rate_factor"]
                Q = max(Q, 0.01)
                effective_wind_speed = max(req.wind_speed * met["wind_speed_factor"], 0.1)
                
                if req.accident_type == AccidentType.HEAVY_GAS or is_heavy_gas(chem["density_gas"]):
                    r = heavy_gas_dispersion(release_rate=Q, gas_density=chem["density_gas"], wind_speed=effective_wind_speed, wind_direction=req.wind_direction)
                else:
                    r = gaussian_dispersion(
                        release_rate=Q, 
                        wind_speed=effective_wind_speed, 
                        wind_direction=req.wind_direction, 
                        stability=req.atmospheric_stability
                    )
                result.concentration_field = r.get("concentration_field", [])
                
                # 为右侧图表提供曲线数据
                curve_data = {}
                for pt in result.concentration_field:
                    val = pt.get("centerline_concentration_mg", pt.get("concentration_mg", 0))
                    curve_data[str(pt["x"])] = round(val, 2)
                result.concentration_curve = curve_data

                idlh = chem.get("idlh_ppm", 500)
                result.death_radius = _estimate_toxic_radius(r.get("concentration_field", []), idlh)
                result.serious_injury_radius = result.death_radius * 1.5
                result.minor_injury_radius = result.death_radius * 2.5
                result.property_damage_radius = result.death_radius * 3.5
                _apply_radius_factor(result, met["dispersion_radius_factor"])

            elif req.accident_type == AccidentType.FLASH_FIRE:
                Q = liquid_release_rate * met["release_rate_factor"]
                Q = max(Q, 0.01)
                r = gaussian_dispersion(release_rate=Q, wind_speed=max(req.wind_speed * met["wind_speed_factor"], 0.1), stability=req.atmospheric_stability)
                result.concentration_field = r.get("concentration_field", [])
                lfl = chem.get("explosion_lower", 2.0)
                result.death_radius = _estimate_lfl_radius(r.get("concentration_field", []), lfl)
                result.serious_injury_radius = result.death_radius * 1.2
                result.minor_injury_radius = result.death_radius * 1.5
                result.property_damage_radius = result.death_radius * 2.0
                _apply_radius_factor(result, met["dispersion_radius_factor"])

            elif req.accident_type in (AccidentType.ATOMIC_BOMB, AccidentType.HYDROGEN_BOMB):
                nuclear_yield = req.yield_kt
                if req.accident_type == AccidentType.HYDROGEN_BOMB:
                    nuclear_yield = max(req.yield_kt, 300)
                r = nuclear_blast(
                    yield_kt=nuclear_yield,
                    burst_height=req.burst_height,
                    burst_type=req.burst_type,
                    thermal_visibility=req.thermal_visibility,
                )
                result.yield_kt = r["yield_kt"]
                result.burst_height_m = r["burst_height_m"]
                result.tnt_equivalent_kg = r["tnt_equivalent_kg"]
                result.fireball_diameter = r["fireball_diameter"]
                result.flame_height = r["flame_height"]
                result.fallout_radius = r["fallout_radius"]
                result.heat_flux_at_distances = r["heat_flux_at_distances"]
                result.overpressure_at_distances = r["overpressure_at_distances"]
                result.death_radius = r["death_radius"]
                result.serious_injury_radius = r["serious_injury_radius"]
                result.minor_injury_radius = r["minor_injury_radius"]
                result.property_damage_radius = r["property_damage_radius"]

            result.risk_zones = _build_risk_zones(result)
            result.timeline = _build_timeline(req, result)

            self._tasks[task_id]["status"] = "completed"
            self._tasks[task_id]["result"] = result

            self._history[task_id] = {"id": task_id, "time": time.time(), "request": req.dict(), "result": result.dict()}

        except Exception as e:
            self._tasks[task_id]["status"] = "failed"
            self._tasks[task_id]["error"] = str(e)
            log.error(f"Simulation {task_id} failed: {e}")

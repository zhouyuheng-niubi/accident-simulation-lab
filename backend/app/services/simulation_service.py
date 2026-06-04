import asyncio
import uuid
import json
import logging
import math
import random
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import numpy as np

logger = logging.getLogger(__name__)

class SimulationService:
    """3D模拟推演服务"""
    
    def __init__(self):
        self.active_simulations = {}
        self.simulation_history = {}
        
    async def create_simulation(self, scenario_data: Dict[str, Any]) -> str:
        """创建新的模拟"""
        simulation_id = str(uuid.uuid4())
        
        # 初始化模拟状态
        simulation_state = {
            "id": simulation_id,
            "scenario_data": scenario_data,
            "status": "initializing",
            "start_time": datetime.now(),
            "current_time": 0,
            "particles": [],
            "fire_effects": [],
            "gas_clouds": [],
            "explosion_waves": [],
            "risk_zones": [],
            "evacuation_routes": [],
            "statistics": {
                "affected_area": 0,
                "evacuation_count": 0,
                "risk_level": "low",
                "temperature_zones": [],
                "gas_concentration": []
            }
        }
        
        # 根据场景类型初始化模拟
        await self._initialize_simulation(simulation_state)
        
        self.active_simulations[simulation_id] = simulation_state
        
        logger.info(f"创建模拟: {simulation_id}")
        return simulation_id
    
    async def _initialize_simulation(self, simulation_state: Dict[str, Any]):
        """初始化模拟场景"""
        scenario_data = simulation_state["scenario_data"]
        accident_type = scenario_data.get("accident_type", "fire")
        
        if accident_type in ["fire", "multiple"]:
            await self._initialize_fire_simulation(simulation_state)
        
        if accident_type in ["explosion", "multiple"]:
            await self._initialize_explosion_simulation(simulation_state)
        
        if accident_type in ["gas_leak", "multiple"]:
            await self._initialize_gas_simulation(simulation_state)
        
        # 计算风险区域
        await self._calculate_risk_zones(simulation_state)
        
        # 生成疏散路线
        await self._generate_evacuation_routes(simulation_state)
        
        simulation_state["status"] = "running"
    
    async def _initialize_fire_simulation(self, simulation_state: Dict[str, Any]):
        """初始化火灾模拟"""
        scenario_data = simulation_state["scenario_data"]
        
        # 火源位置
        fire_source = {
            "position": [0, 0, 0],
            "intensity": 1.0,
            "radius": 5.0,
            "temperature": 1000,
            "spread_rate": 0.5
        }
        
        # 创建火焰粒子
        fire_particles = []
        particle_count = 500
        
        for i in range(particle_count):
            particle = {
                "id": f"fire_{i}",
                "type": "fire",
                "position": [
                    fire_source["position"][0] + random.uniform(-2, 2),
                    fire_source["position"][1] + random.uniform(0, 5),
                    fire_source["position"][2] + random.uniform(-2, 2)
                ],
                "velocity": [
                    random.uniform(-0.2, 0.2),
                    random.uniform(0.1, 0.3),
                    random.uniform(-0.2, 0.2)
                ],
                "lifetime": random.uniform(2, 5),
                "size": random.uniform(0.1, 0.3),
                "temperature": random.uniform(800, 1200),
                "color": self._get_fire_color(random.uniform(800, 1200))
            }
            fire_particles.append(particle)
        
        simulation_state["fire_effects"] = fire_particles
    
    async def _initialize_explosion_simulation(self, simulation_state: Dict[str, Any]):
        """初始化爆炸模拟"""
        scenario_data = simulation_state["scenario_data"]
        
        # 爆炸中心
        explosion_center = [0, 0, 0]
        
        # 爆炸冲击波
        explosion_waves = []
        
        # 创建多个冲击波环
        for i in range(3):
            wave = {
                "id": f"wave_{i}",
                "center": explosion_center.copy(),
                "radius": 0,
                "max_radius": 50 + i * 20,
                "speed": 30 - i * 5,
                "intensity": 1.0 - i * 0.2,
                "damage": 100 - i * 20
            }
            explosion_waves.append(wave)
        
        # 爆炸碎片
        debris_particles = []
        debris_count = 200
        
        for i in range(debris_count):
            angle = random.uniform(0, 2 * math.pi)
            elevation = random.uniform(0, math.pi / 2)
            speed = random.uniform(10, 30)
            
            particle = {
                "id": f"debris_{i}",
                "type": "debris",
                "position": explosion_center.copy(),
                "velocity": [
                    speed * math.sin(elevation) * math.cos(angle),
                    speed * math.sin(elevation) * math.sin(angle),
                    speed * math.cos(elevation)
                ],
                "size": random.uniform(0.1, 0.5),
                "mass": random.uniform(0.1, 1.0),
                "lifetime": random.uniform(3, 8)
            }
            debris_particles.append(particle)
        
        simulation_state["explosion_waves"] = explosion_waves
        simulation_state["particles"].extend(debris_particles)
    
    async def _initialize_gas_simulation(self, simulation_state: Dict[str, Any]):
        """初始化气体扩散模拟"""
        scenario_data = simulation_state["scenario_data"]
        chemical_type = scenario_data.get("chemical_type", "benzene")
        wind_speed = scenario_data.get("wind_speed", 5)
        leak_amount = scenario_data.get("leak_amount", 1000)
        
        # 气体云团
        gas_clouds = []
        
        # 根据泄漏量计算云团数量
        cloud_count = min(int(leak_amount / 100), 20)
        
        for i in range(cloud_count):
            cloud = {
                "id": f"cloud_{i}",
                "type": chemical_type,
                "position": [
                    -10 + random.uniform(-5, 5),
                    random.uniform(0, 3),
                    -10 + random.uniform(-5, 5)
                ],
                "velocity": [
                    wind_speed * random.uniform(0.8, 1.2) + random.uniform(-0.5, 0.5),
                    random.uniform(-0.1, 0.2),
                    random.uniform(-0.3, 0.3)
                ],
                "size": random.uniform(2, 5),
                "concentration": random.uniform(0.5, 1.0),
                "density": self._get_gas_density(chemical_type),
                "lifetime": random.uniform(30, 60)
            }
            gas_clouds.append(cloud)
        
        simulation_state["gas_clouds"] = gas_clouds
    
    async def _calculate_risk_zones(self, simulation_state: Dict[str, Any]):
        """计算风险区域"""
        scenario_data = simulation_state["scenario_data"]
        accident_type = scenario_data.get("accident_type", "fire")
        
        risk_zones = []
        
        if accident_type == "fire":
            # 火灾风险区域
            zones = [
                {
                    "id": "fire_high",
                    "type": "high_risk",
                    "center": [0, 0, 0],
                    "radius": 20,
                    "risk_level": "high",
                    "description": "高温危险区域"
                },
                {
                    "id": "fire_medium",
                    "type": "medium_risk",
                    "center": [0, 0, 0],
                    "radius": 50,
                    "risk_level": "medium",
                    "description": "热辐射影响区域"
                },
                {
                    "id": "fire_low",
                    "type": "low_risk",
                    "center": [0, 0, 0],
                    "radius": 100,
                    "risk_level": "low",
                    "description": "安全观察区域"
                }
            ]
            risk_zones.extend(zones)
        
        elif accident_type == "explosion":
            # 爆炸风险区域
            zones = [
                {
                    "id": "explosion_critical",
                    "type": "critical_risk",
                    "center": [0, 0, 0],
                    "radius": 30,
                    "risk_level": "critical",
                    "description": "爆炸核心区域"
                },
                {
                    "id": "explosion_high",
                    "type": "high_risk",
                    "center": [0, 0, 0],
                    "radius": 80,
                    "risk_level": "high",
                    "description": "冲击波影响区域"
                },
                {
                    "id": "explosion_medium",
                    "type": "medium_risk",
                    "center": [0, 0, 0],
                    "radius": 200,
                    "risk_level": "medium",
                    "description": "碎片飞溅区域"
                }
            ]
            risk_zones.extend(zones)
        
        elif accident_type == "gas_leak":
            # 气体泄漏风险区域
            wind_speed = scenario_data.get("wind_speed", 5)
            wind_direction = 0  # 假设风向为东
            
            zones = [
                {
                    "id": "gas_critical",
                    "type": "critical_risk",
                    "center": [-10, 0, -10],
                    "radius": 30,
                    "risk_level": "critical",
                    "description": "高浓度危险区域"
                },
                {
                    "id": "gas_high",
                    "type": "high_risk",
                    "center": [-10 + wind_speed * 5, 0, -10],
                    "radius": 60,
                    "risk_level": "high",
                    "description": "有毒气体扩散区域"
                },
                {
                    "id": "gas_medium",
                    "type": "medium_risk",
                    "center": [-10 + wind_speed * 10, 0, -10],
                    "radius": 100,
                    "risk_level": "medium",
                    "description": "低浓度影响区域"
                }
            ]
            risk_zones.extend(zones)
        
        simulation_state["risk_zones"] = risk_zones
    
    async def _generate_evacuation_routes(self, simulation_state: Dict[str, Any]):
        """生成疏散路线"""
        risk_zones = simulation_state["risk_zones"]
        
        evacuation_routes = []
        
        # 基于风险区域生成安全疏散路线
        safe_zones = [
            {"id": "safe_1", "position": [150, 0, 150], "capacity": 500},
            {"id": "safe_2", "position": [-150, 0, 150], "capacity": 500},
            {"id": "safe_3", "position": [150, 0, -150], "capacity": 500},
            {"id": "safe_4", "position": [-150, 0, -150], "capacity": 500}
        ]
        
        for safe_zone in safe_zones:
            route = {
                "id": f"route_{safe_zone['id']}",
                "start_point": [0, 0, 0],
                "end_point": safe_zone["position"],
                "waypoints": self._calculate_waypoints([0, 0, 0], safe_zone["position"], risk_zones),
                "distance": self._calculate_distance([0, 0, 0], safe_zone["position"]),
                "estimated_time": 10,  # 分钟
                "capacity": safe_zone["capacity"],
                "status": "available"
            }
            evacuation_routes.append(route)
        
        simulation_state["evacuation_routes"] = evacuation_routes
    
    def _calculate_waypoints(self, start: List[float], end: List[float], risk_zones: List[Dict]) -> List[List[float]]:
        """计算避让风险区域的路径点"""
        waypoints = [start]
        
        # 简化的路径规划 - 避开高风险区域
        mid_point = [
            (start[0] + end[0]) / 2,
            (start[1] + end[1]) / 2,
            (start[2] + end[2]) / 2
        ]
        
        # 检查中点是否在风险区域内
        in_risk_zone = False
        for zone in risk_zones:
            if zone["risk_level"] in ["critical", "high"]:
                distance = math.sqrt(
                    (mid_point[0] - zone["center"][0]) ** 2 +
                    (mid_point[1] - zone["center"][1]) ** 2 +
                    (mid_point[2] - zone["center"][2]) ** 2
                )
                if distance < zone["radius"]:
                    in_risk_zone = True
                    break
        
        if in_risk_zone:
            # 调整中点避开风险区域
            mid_point[0] += 50 if mid_point[0] > 0 else -50
            mid_point[2] += 50 if mid_point[2] > 0 else -50
        
        waypoints.append(mid_point)
        waypoints.append(end)
        
        return waypoints
    
    def _calculate_distance(self, point1: List[float], point2: List[float]) -> float:
        """计算两点间距离"""
        return math.sqrt(
            (point1[0] - point2[0]) ** 2 +
            (point1[1] - point2[1]) ** 2 +
            (point1[2] - point2[2]) ** 2
        )
    
    def _get_fire_color(self, temperature: float) -> str:
        """根据温度获取火焰颜色"""
        if temperature < 900:
            return "#ff4500"  # 橙红色
        elif temperature < 1100:
            return "#ff6347"  # 番茄红
        else:
            return "#ffff00"  # 黄色
    
    def _get_gas_density(self, chemical_type: str) -> float:
        """获取气体密度"""
        density_map = {
            "benzene": 2.77,      # 相对于空气
            "chlorine": 2.95,
            "ammonia": 0.59,
            "lng": 0.55
        }
        return density_map.get(chemical_type, 1.0)
    
    async def update_simulation(self, simulation_id: str, delta_time: float):
        """更新模拟状态"""
        if simulation_id not in self.active_simulations:
            return
        
        simulation = self.active_simulations[simulation_id]
        simulation["current_time"] += delta_time
        
        # 更新粒子
        await self._update_particles(simulation, delta_time)
        
        # 更新火焰效果
        await self._update_fire_effects(simulation, delta_time)
        
        # 更新气体云团
        await self._update_gas_clouds(simulation, delta_time)
        
        # 更新爆炸冲击波
        await self._update_explosion_waves(simulation, delta_time)
        
        # 更新统计信息
        await self._update_statistics(simulation)
    
    async def _update_particles(self, simulation: Dict[str, Any], delta_time: float):
        """更新粒子状态"""
        particles = simulation["particles"]
        particles_to_remove = []
        
        for particle in particles:
            # 更新位置
            particle["position"][0] += particle["velocity"][0] * delta_time
            particle["position"][1] += particle["velocity"][1] * delta_time
            particle["position"][2] += particle["velocity"][2] * delta_time
            
            # 应用重力
            if particle["type"] == "debris":
                particle["velocity"][1] -= 9.8 * delta_time
            
            # 更新生命Maintainer期
            particle["lifetime"] -= delta_time
            
            # 移除过期粒子
            if particle["lifetime"] <= 0:
                particles_to_remove.append(particle)
        
        for particle in particles_to_remove:
            particles.remove(particle)
    
    async def _update_fire_effects(self, simulation: Dict[str, Any], delta_time: float):
        """更新火焰效果"""
        fire_effects = simulation["fire_effects"]
        
        for fire in fire_effects:
            # 更新火焰粒子
            fire["position"][1] += fire["velocity"][1] * delta_time
            fire["lifetime"] -= delta_time
            
            # 重置过期粒子
            if fire["lifetime"] <= 0:
                fire["position"][1] = 0
                fire["position"][0] = random.uniform(-2, 2)
                fire["position"][2] = random.uniform(-2, 2)
                fire["lifetime"] = random.uniform(2, 5)
                fire["velocity"][1] = random.uniform(0.1, 0.3)
    
    async def _update_gas_clouds(self, simulation: Dict[str, Any], delta_time: float):
        """更新气体云团"""
        gas_clouds = simulation["gas_clouds"]
        scenario_data = simulation["scenario_data"]
        wind_speed = scenario_data.get("wind_speed", 5)
        
        for cloud in gas_clouds:
            # 更新位置
            cloud["position"][0] += cloud["velocity"][0] * delta_time
            cloud["position"][1] += cloud["velocity"][1] * delta_time
            cloud["position"][2] += cloud["velocity"][2] * delta_time
            
            # 扩散效果
            cloud["size"] += 0.1 * delta_time
            cloud["concentration"] *= 0.99  # 浓度衰减
            
            # 更新生命Maintainer期
            cloud["lifetime"] -= delta_time
    
    async def _update_explosion_waves(self, simulation: Dict[str, Any], delta_time: float):
        """更新爆炸冲击波"""
        explosion_waves = simulation["explosion_waves"]
        
        for wave in explosion_waves:
            # 扩散冲击波
            wave["radius"] += wave["speed"] * delta_time
            
            # 强度衰减
            if wave["radius"] > 0:
                wave["intensity"] *= 0.95
    
    async def _update_statistics(self, simulation: Dict[str, Any]):
        """更新统计信息"""
        stats = simulation["statistics"]
        
        # 计算影响区域
        total_area = 0
        for zone in simulation["risk_zones"]:
            area = math.pi * zone["radius"] ** 2
            total_area = max(total_area, area)
        
        stats["affected_area"] = int(total_area)
        
        # 计算疏散人数（基于影响区域估算）
        population_density = 0.01  # 人/平方米
        stats["evacuation_count"] = int(total_area * population_density)
        
        # 更新风险等级
        if simulation["risk_zones"]:
            highest_risk = max(zone["risk_level"] for zone in simulation["risk_zones"])
            stats["risk_level"] = highest_risk
    
    async def get_simulation_data(self, simulation_id: str) -> Optional[Dict[str, Any]]:
        """获取模拟数据"""
        if simulation_id not in self.active_simulations:
            return None
        
        simulation = self.active_simulations[simulation_id]
        
        # 更新模拟
        await self.update_simulation(simulation_id, 0.1)
        
        return {
            "simulation_id": simulation_id,
            "status": simulation["status"],
            "current_time": simulation["current_time"],
            "particles": simulation["particles"],
            "fire_effects": simulation["fire_effects"],
            "gas_clouds": simulation["gas_clouds"],
            "explosion_waves": simulation["explosion_waves"],
            "risk_zones": simulation["risk_zones"],
            "evacuation_routes": simulation["evacuation_routes"],
            "statistics": simulation["statistics"]
        }
    
    async def stop_simulation(self, simulation_id: str):
        """停止模拟"""
        if simulation_id in self.active_simulations:
            simulation = self.active_simulations[simulation_id]
            simulation["status"] = "stopped"
            
            # 移动到历史记录
            self.simulation_history[simulation_id] = simulation
            del self.active_simulations[simulation_id]
            
            logger.info(f"停止模拟: {simulation_id}")
            
            return True
        return False
    
    def get_active_simulations(self) -> List[str]:
        """获取活跃模拟列表"""
        return list(self.active_simulations.keys())

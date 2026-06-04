"""数据模型定义"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum


class AccidentType(str, Enum):
    POOL_FIRE = "pool_fire"
    JET_FIRE = "jet_fire"
    FLASH_FIRE = "flash_fire"
    VCE = "vce"
    BLEVE = "bleve"
    HEAVY_GAS = "heavy_gas"
    LIGHT_GAS = "light_gas"
    ATOMIC_BOMB = "atomic_bomb"
    HYDROGEN_BOMB = "hydrogen_bomb"


class WeatherCondition(str, Enum):
    SUNNY = "sunny"
    CLOUDY = "cloudy"
    RAINY = "rainy"
    WINDY = "windy"


class ChemicalInfo(BaseModel):
    name: str
    name_cn: str
    molecular_weight: float
    boiling_point: float
    density_liquid: float = 0
    density_gas: float = 0
    combustion_heat: float = 0
    burn_rate: float = 0
    cp: float = 0
    vapor_heat: float = 0
    flash_point: Optional[float] = None
    explosion_lower: Optional[float] = None
    explosion_upper: Optional[float] = None
    toxicity_a: Optional[float] = None
    toxicity_b: Optional[float] = None
    toxicity_n: Optional[float] = None


class SimulationRequest(BaseModel):
    accident_type: AccidentType = AccidentType.POOL_FIRE
    chemical: str = "gasoline"
    leak_mass: float = Field(1000, ge=1, le=1000000000, description="泄漏质量(kg)")
    tank_pressure: float = Field(101325, description="储罐压力(Pa)")
    ambient_pressure: float = Field(101325, description="环境压力(Pa)")
    ambient_temp: float = Field(293, description="环境温度(K)")
    wind_speed: float = Field(3.0, ge=0, le=30, description="风速(m/s)")
    wind_direction: float = Field(0, ge=0, le=360, description="风向(度)")
    atmospheric_stability: str = Field("D", description="大气稳定度(A-F)")
    ground_type: str = Field("concrete", description="地面类型")
    leak_diameter: float = Field(0.05, description="泄漏口直径(m)")
    duration: int = Field(600, description="模拟时长(秒)")
    yield_kt: float = Field(15, ge=0.1, le=10000000, description="爆炸当量(kt TNT)")
    burst_height: float = Field(600, ge=0, le=100000, description="爆高(m)")
    burst_type: str = Field("airburst", description="爆炸方式: airburst/surface")
    thermal_visibility: float = Field(0.9, ge=0.1, le=1.5, description="热辐射透过系数")
    weather_condition: str = Field("sunny", description="天气类型: sunny/cloudy/rainy/windy/foggy/snow")
    humidity: float = Field(60, ge=0, le=100, description="相对湿度(%)")
    cloud_cover: float = Field(20, ge=0, le=100, description="云量(%)")
    precipitation: float = Field(0, ge=0, le=500, description="降水强度(mm/h)")
    terrain_type: str = Field("urban", description="地形地貌: urban/suburban/mountain/coastal/valley/plain/forest/industrial")
    terrain_slope: float = Field(2, ge=0, le=90, description="地形坡度(°)")
    surface_roughness: float = Field(0.8, ge=0.01, le=5.0, description="地表粗糙度长度(m)")


class SimulationResult(BaseModel):
    accident_type: str
    chemical: str
    # 几何参数
    flame_height: Optional[float] = None
    flame_length: Optional[float] = None
    pool_diameter: Optional[float] = None
    fireball_diameter: Optional[float] = None
    yield_kt: Optional[float] = None
    burst_height_m: Optional[float] = None
    tnt_equivalent_kg: Optional[float] = None
    fallout_radius: Optional[float] = None
    # 影响范围
    death_radius: float = 0
    serious_injury_radius: float = 0
    minor_injury_radius: float = 0
    property_damage_radius: float = 0
    # 热辐射
    heat_flux_at_distances: Dict[str, float] = {}
    # 超压(爆炸)
    overpressure_at_distances: Dict[str, float] = {}
    # 浓度(毒气)
    concentration_field: List[Dict[str, Any]] = []
    concentration_curve: Dict[str, float] = {}
    # 时间线数据(供3D动画)
    timeline: List[Dict[str, Any]] = []
    # 风险区域
    risk_zones: List[Dict[str, Any]] = []


class AIAnalysisRequest(BaseModel):
    accident_type: str = "pool_fire"
    chemical: str = "gasoline"
    leak_mass: float = 1000
    wind_speed: float = 3.0
    wind_direction: float = Field(0, ge=0, le=360, description="风向(度)")
    weather: str = "sunny"
    humidity: float = 60
    precipitation: float = 0
    terrain_type: str = "urban"
    terrain_slope: float = 2
    surface_roughness: float = 0.8
    description: str = ""


class AIAnalysisResponse(BaseModel):
    risk_level: str
    summary: str
    emergency_measures: List[str]
    evacuation_advice: str
    resource_needs: List[str]
    prevention: List[str]
    estimated_duration: str
    confidence: float

"""事故后果严重度计算
参考: 事故后果模拟设计文档 2.5.3"""
import math
from typing import Dict, List

# ── 化学品数据库 ──
CHEMICALS = {
    "gasoline": {
        "name_cn": "汽油", "molecular_weight": 100, "boiling_point": 343,
        "density_liquid": 750, "density_gas": 3.4, "combustion_heat": 44000,
        "burn_rate": 0.055, "cp": 2.0, "vapor_heat": 330,
        "flash_point": -43, "explosion_lower": 1.4, "explosion_upper": 7.6,
    },
    "benzene": {
        "name_cn": "苯", "molecular_weight": 78.11, "boiling_point": 353,
        "density_liquid": 879, "density_gas": 2.77, "combustion_heat": 40600,
        "burn_rate": 0.08, "cp": 1.74, "vapor_heat": 394,
        "flash_point": -11, "explosion_lower": 1.2, "explosion_upper": 8.0,
        "toxicity_a": -9.83, "toxicity_b": 2.0, "toxicity_n": 2,
    },
    "chlorine": {
        "name_cn": "氯气", "molecular_weight": 70.9, "boiling_point": 239,
        "density_liquid": 1560, "density_gas": 2.95, "combustion_heat": 0,
        "burn_rate": 0, "cp": 0.48, "vapor_heat": 288,
        "toxicity_a": -8.29, "toxicity_b": 0.92, "toxicity_n": 2,
        "idlh_ppm": 10, "erpg2_ppm": 3,
    },
    "ammonia": {
        "name_cn": "氨气", "molecular_weight": 17.03, "boiling_point": 240,
        "density_liquid": 682, "density_gas": 0.73, "combustion_heat": 18600,
        "burn_rate": 0, "cp": 2.06, "vapor_heat": 1370,
        "flash_point": None, "explosion_lower": 15, "explosion_upper": 28,
        "toxicity_a": -15.8, "toxicity_b": 2.0, "toxicity_n": 2,
        "idlh_ppm": 300, "erpg2_ppm": 200,
    },
    "lng": {
        "name_cn": "液化天然气", "molecular_weight": 16.04, "boiling_point": 111.5,
        "density_liquid": 450, "density_gas": 0.72, "combustion_heat": 50000,
        "burn_rate": 0.078, "cp": 2.22, "vapor_heat": 510,
        "explosion_lower": 5, "explosion_upper": 15,
    },
    "lpg": {
        "name_cn": "液化石油气", "molecular_weight": 44, "boiling_point": 231,
        "density_liquid": 580, "density_gas": 1.88, "combustion_heat": 46000,
        "burn_rate": 0.078, "cp": 1.67, "vapor_heat": 426,
        "explosion_lower": 1.5, "explosion_upper": 9.5,
    },
    "hydrogen": {
        "name_cn": "氢气", "molecular_weight": 2.016, "boiling_point": 20.4,
        "density_liquid": 70, "density_gas": 0.09, "combustion_heat": 120000,
        "burn_rate": 0.1, "cp": 14.3, "vapor_heat": 449,
        "explosion_lower": 4, "explosion_upper": 75,
    },
    "ethylene_oxide": {
        "name_cn": "环氧乙烷", "molecular_weight": 44.05, "boiling_point": 283.6,
        "density_liquid": 882, "density_gas": 1.52, "combustion_heat": 29000,
        "burn_rate": 0.07, "cp": 1.95, "vapor_heat": 581,
        "flash_point": -20, "explosion_lower": 3, "explosion_upper": 100,
        "toxicity_a": -6.19, "toxicity_b": 1.0, "toxicity_n": 1,
    },
}


def get_chemical(name: str) -> Dict:
    """获取化学品信息"""
    return CHEMICALS.get(name, CHEMICALS["gasoline"])


def thermal_dose_death_prob(heat_flux_kw: float, exposure_time: float = 30) -> float:
    """热辐射致死概率 (热剂量-概率模型)
    Pr = -14.9 + 2.56 * ln(t * q^(4/3))
    """
    if heat_flux_kw <= 0 or exposure_time <= 0:
        return 0
    V = exposure_time * (heat_flux_kw * 1000) ** (4 / 3)
    if V <= 0:
        return 0
    Pr = -14.9 + 2.56 * math.log(V)
    return _probit_to_probability(Pr)


def overpressure_death_prob(overpressure_kpa: float) -> float:
    """超压致死概率
    Pr = -77.1 + 6.91 * ln(ΔP)  (ΔP in Pa)
    """
    if overpressure_kpa <= 0:
        return 0
    dp_pa = overpressure_kpa * 1000
    Pr = -77.1 + 6.91 * math.log(dp_pa)
    return _probit_to_probability(Pr)


def toxic_death_prob(concentration_mg: float, exposure_time: float, a: float, b: float, n: float) -> float:
    """毒物致死概率
    Pr = a + b * ln(C^n * t)
    """
    if concentration_mg <= 0 or exposure_time <= 0:
        return 0
    V = (concentration_mg ** n) * exposure_time
    if V <= 0:
        return 0
    Pr = a + b * math.log(V)
    return _probit_to_probability(Pr)


def consequence_severity(
    death_radius: float,
    serious_injury_radius: float,
    minor_injury_radius: float,
    property_radius: float,
    population_density: float = 50,  # 人/km²
) -> Dict:
    """事故后果严重度评估"""
    # 估算各区域人数
    death_area = math.pi * (death_radius / 1000) ** 2  # km²
    serious_area = math.pi * (serious_injury_radius / 1000) ** 2 - death_area
    minor_area = math.pi * (minor_injury_radius / 1000) ** 2 - serious_area - death_area
    property_area = math.pi * (property_radius / 1000) ** 2

    estimated_deaths = max(int(death_area * population_density), 0)
    estimated_serious = max(int(serious_area * population_density), 0)
    estimated_minor = max(int(minor_area * population_density), 0)

    # 严重度等级
    if estimated_deaths >= 30 or death_radius >= 200:
        level = "特别重大"
        color = "#ff0000"
    elif estimated_deaths >= 10 or death_radius >= 100:
        level = "重大"
        color = "#ff4500"
    elif estimated_deaths >= 3 or death_radius >= 50:
        level = "较大"
        color = "#ff8c00"
    else:
        level = "一般"
        color = "#ffd700"

    return {
        "severity_level": level,
        "severity_color": color,
        "estimated_deaths": estimated_deaths,
        "estimated_serious_injuries": estimated_serious,
        "estimated_minor_injuries": estimated_minor,
        "total_affected_area_km2": round(property_area, 4),
        "death_area_km2": round(death_area, 6),
    }


def _probit_to_probability(Pr: float) -> float:
    """概率单位转概率值 (正态分布CDF近似)"""
    if Pr <= 0:
        return 0
    if Pr >= 10:
        return 1.0
    # 标准正态CDF近似
    x = Pr - 5  # 转标准正态
    t = 1 / (1 + 0.2316419 * abs(x))
    d = 0.3989422802 * math.exp(-x * x / 2)
    p = d * t * (0.3193815 + t * (-0.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274))))
    if x > 0:
        p = 1 - p
    return round(min(max(p, 0), 1), 4)

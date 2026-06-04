"""火灾计算模型 - 基于AQ/T 3046-2013 & 事故后果模拟设计文档"""
import math
from typing import Dict, Tuple

# 地面最小物料层厚度(m)
GROUND_THICKNESS = {
    "grass": 0.020,
    "rough": 0.025,
    "flat": 0.010,
    "concrete": 0.005,
    "water": 0.0018,
}


def pool_fire(
    mass_kg: float,
    liquid_density: float,
    burn_rate: float,
    combustion_heat: float,
    ground_type: str = "concrete",
    air_density: float = 1.293,
    radiation_fraction: float = 0.15,
) -> Dict:
    """
    池火灾计算模型
    参考: 事故后果模拟设计文档 2.5.1.1
    """
    g = 9.81
    h_min = GROUND_THICKNESS.get(ground_type, 0.005)

    # ① 池面积与直径
    pool_area = mass_kg / (liquid_density * h_min)
    pool_diameter = math.sqrt(4 * pool_area / math.pi)

    # ② 火焰高度  h_f = 42 * D * [m_f / (ρ0 * g * D)]^0.61
    ratio = burn_rate / (air_density * g * pool_diameter)
    flame_height = 42.0 * pool_diameter * (ratio ** 0.61)

    # ③ 火焰表面热通量
    numerator = 0.25 * pool_diameter**2 * combustion_heat * burn_rate * radiation_fraction
    denominator = 0.25 * pool_diameter**2 + pool_diameter * flame_height
    q0 = numerator / denominator if denominator > 0 else 0  # kW/m²

    # ④ 不同距离处的热辐射通量
    distances = [10, 20, 30, 50, 80, 100, 150, 200, 300]
    heat_flux = {}

    for x in distances:
        s = 2 * x / pool_diameter if pool_diameter > 0 else 999
        h_ratio = 2 * flame_height / pool_diameter if pool_diameter > 0 else 0
        Vs = _view_factor(s, h_ratio)
        tau = 1 - 0.058 * math.log(max(x, 1))
        tau = max(tau, 0.1)
        qx = q0 * tau * Vs
        heat_flux[str(x)] = round(qx, 2)

    # 用二分法精确计算各伤害半径(找到辐射降到阈值以下的距离)
    death_r = _estimate_radius(q0, 25.0, pool_diameter, flame_height)
    serious_r = _estimate_radius(q0, 12.5, pool_diameter, flame_height)
    minor_r = _estimate_radius(q0, 4.0, pool_diameter, flame_height)
    property_r = _estimate_radius(q0, 1.6, pool_diameter, flame_height)

    return {
        "pool_area": round(pool_area, 1),
        "pool_diameter": round(pool_diameter, 2),
        "flame_height": round(flame_height, 2),
        "surface_heat_flux_kw": round(q0, 2),
        "heat_flux_at_distances": heat_flux,
        "death_radius": round(death_r, 1),
        "serious_injury_radius": round(serious_r, 1),
        "minor_injury_radius": round(minor_r, 1),
        "property_damage_radius": round(property_r, 1),
    }


def jet_fire(
    combustion_heat: float,
    mass_flow_rate: float,
    radiation_fraction: float = 0.15,
) -> Dict:
    """
    喷射火计算模型
    参考: 事故后果模拟设计文档 2.5.1.2
    L = (H_c * m)^0.444 / 161.66
    """
    # ① 火焰长度
    L = (combustion_heat * mass_flow_rate) ** 0.444 / 161.66

    # ② 不同距离处的热辐射通量  q(x) = f * H_c * m / (4π * x² * 1000)
    distances = [10, 20, 30, 50, 80, 100, 150, 200]
    heat_flux = {}
    for x in distances:
        tau = 1 - 0.0565 * math.log(max(x, 1))
        tau = max(tau, 0.1)
        qx = radiation_fraction * combustion_heat * mass_flow_rate / (4 * math.pi * x**2 * 1000)
        qx *= tau
        heat_flux[str(x)] = round(qx, 2)

    death_r = _estimate_radius_jet(radiation_fraction, combustion_heat, mass_flow_rate, 25.0)
    serious_r = _estimate_radius_jet(radiation_fraction, combustion_heat, mass_flow_rate, 12.5)
    minor_r = _estimate_radius_jet(radiation_fraction, combustion_heat, mass_flow_rate, 4.0)

    return {
        "flame_length": round(L, 2),
        "heat_flux_at_distances": heat_flux,
        "death_radius": round(death_r, 1),
        "serious_injury_radius": round(serious_r, 1),
        "minor_injury_radius": round(minor_r, 1),
    }


# ──────────── 辅助函数 ────────────

def _view_factor(s: float, h: float) -> float:
    """简化的视角系数计算"""
    if s <= 0.1:
        return 0.9
    if s <= 1:
        return 0.5 / s
    return 0.25 / (s ** 1.5) * (1 + h * 0.1)


def _estimate_radius(q0: float, threshold: float, D: float, H: float) -> float:
    """二分法估算达到特定热辐射阈值的距离"""
    lo, hi = 1.0, 2000.0
    for _ in range(50):
        mid = (lo + hi) / 2
        s = 2 * mid / D if D > 0 else 999
        h_ratio = 2 * H / D if D > 0 else 0
        Vs = _view_factor(s, h_ratio)
        tau = max(1 - 0.058 * math.log(max(mid, 1)), 0.1)
        qx = q0 * tau * Vs
        if qx > threshold:
            lo = mid
        else:
            hi = mid
    return round((lo + hi) / 2, 1)


def _estimate_radius_jet(f: float, Hc: float, m: float, threshold: float) -> float:
    """估算喷射火影响半径"""
    # q = f*Hc*m / (4π*x²*1000) * τ  → x = sqrt(f*Hc*m*τ / (4π*1000*q))
    tau = 0.8
    val = f * Hc * m * tau / (4 * math.pi * 1000 * threshold)
    return math.sqrt(max(val, 0))

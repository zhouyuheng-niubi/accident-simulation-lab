"""爆炸计算模型 - VCE & BLEVE
参考: 事故后果模拟设计文档 2.5.1.4 / 2.5.1.5 & AQ/T 3046-2013"""
import math
from typing import Dict


def vce_tnt(
    mass_kg: float,
    combustion_heat: float,
    flash_fraction: float = 0.1,
    tnt_equivalence: float = 0.04,
    tnt_heat: float = 4520,  # kJ/kg
) -> Dict:
    """
    蒸气云爆炸 - TNT当量法
    W_TNT = α * Wf * Qf / Q_TNT
    """
    # TNT等效质量
    W_fuel = mass_kg * flash_fraction  # 参与爆炸的燃料质量
    W_tnt = tnt_equivalence * W_fuel * combustion_heat / tnt_heat

    # 不同超压对应的比例距离 (Hopkinson-Cranz缩放律)
    # ΔP(kPa)  →  Z = R / W_tnt^(1/3)
    overpressure_table = {
        "death":          (100.0, "死亡区"),
        "serious_injury": (50.0,  "重伤区"),
        "minor_injury":   (20.0,  "轻伤区"),
        "glass_break":    (5.0,   "玻璃破碎区"),
        "property":       (2.0,   "财产损失区"),
    }

    # Z-ΔP 关系(简化经验公式): ΔP = 84.3 / Z + 810 / Z² + 6520 / Z³  (kPa, Z>0.5)
    # 反解 Z: 用二分法
    results = {}
    w13 = W_tnt ** (1 / 3) if W_tnt > 0 else 0.001

    for key, (target_kpa, label) in overpressure_table.items():
        z = _solve_z_for_overpressure(target_kpa)
        radius = z * w13
        results[key] = {"radius": round(radius, 1), "overpressure_kpa": target_kpa, "label": label}

    # 不同距离处的超压
    distances = [10, 20, 30, 50, 80, 100, 150, 200, 300, 500]
    overpressure_at_dist = {}
    for d in distances:
        z = d / w13 if w13 > 0 else 999
        dp = _overpressure_from_z(z)
        overpressure_at_dist[str(d)] = round(dp, 2)

    return {
        "tnt_equivalent_kg": round(W_tnt, 2),
        "fuel_mass_kg": round(W_fuel, 2),
        "zones": results,
        "overpressure_at_distances": overpressure_at_dist,
        "death_radius": results["death"]["radius"],
        "serious_injury_radius": results["serious_injury"]["radius"],
        "minor_injury_radius": results["minor_injury"]["radius"],
        "property_damage_radius": results["property"]["radius"],
    }


def bleve(
    mass_kg: float,
    combustion_heat: float,
    liquid_density: float = 500,
    radiation_fraction: float = 0.25,
    burn_duration_factor: float = 0.45,
) -> Dict:
    """
    BLEVE 沸腾液体扩展蒸气云爆炸(火球)
    参考: 事故后果模拟设计文档 2.5.1.5
    火球直径: D = 6.48 * M^0.325
    持续时间: t = 0.852 * M^0.26
    """
    M = mass_kg

    # 火球直径(m)
    D_fireball = 6.48 * (M ** 0.325)

    # 持续时间(s)
    t_duration = 0.852 * (M ** 0.26)

    # 火球中心高度  H = 0.75 * D
    H_center = 0.75 * D_fireball

    # 火球表面热辐射强度 E = f * M * Hc / (π * D² * t)  [Hc: kJ/kg → E: kW/m²]
    surface_area = math.pi * D_fireball ** 2
    E = radiation_fraction * M * combustion_heat / (surface_area * t_duration) if surface_area * t_duration > 0 else 0

    # 不同距离处的热辐射
    distances = [20, 50, 80, 100, 150, 200, 300, 500]
    heat_flux = {}
    for x in distances:
        # 到火球中心的距离
        L = math.sqrt(x ** 2 + H_center ** 2)
        # 视角系数(简化为 (D/2L)^2 )
        Fv = (D_fireball / (2 * L)) ** 2 if L > 0 else 0
        tau = max(1 - 0.058 * math.log(max(L, 1)), 0.1)
        qx = E * Fv * tau
        heat_flux[str(x)] = round(qx, 2)

    # 估算各伤害半径
    death_r = _estimate_bleve_radius(E, D_fireball, H_center, 25.0)
    serious_r = _estimate_bleve_radius(E, D_fireball, H_center, 12.5)
    minor_r = _estimate_bleve_radius(E, D_fireball, H_center, 4.0)

    return {
        "fireball_diameter": round(D_fireball, 1),
        "fireball_duration_s": round(t_duration, 2),
        "fireball_center_height": round(H_center, 1),
        "surface_emissive_power_kw": round(E, 1),
        "heat_flux_at_distances": heat_flux,
        "death_radius": round(death_r, 1),
        "serious_injury_radius": round(serious_r, 1),
        "minor_injury_radius": round(minor_r, 1),
    }


# ──────────── 辅助函数 ────────────

def _overpressure_from_z(z: float) -> float:
    """由比例距离Z计算超压(kPa)"""
    if z <= 0.05:
        return 10000
    if z > 100:
        return 0
    return 84.3 / z + 810 / z ** 2 + 6520 / z ** 3


def _solve_z_for_overpressure(target_kpa: float) -> float:
    """二分法求解给定超压对应的比例距离Z"""
    lo, hi = 0.05, 200.0
    for _ in range(60):
        mid = (lo + hi) / 2
        dp = _overpressure_from_z(mid)
        if dp > target_kpa:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def _estimate_bleve_radius(E: float, D: float, H: float, threshold: float) -> float:
    """估算BLEVE火球辐射达到阈值的水平距离"""
    lo, hi = 1.0, 3000.0
    for _ in range(60):
        mid = (lo + hi) / 2
        L = math.sqrt(mid ** 2 + H ** 2)
        Fv = (D / (2 * L)) ** 2 if L > 0 else 0
        tau = max(1 - 0.058 * math.log(max(L, 1)), 0.1)
        qx = E * Fv * tau
        if qx > threshold:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2

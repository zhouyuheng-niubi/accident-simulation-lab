"""毒气扩散计算模型 - 重气云 & 非重气云(高斯)
参考: 事故后果模拟设计文档 2.5.2"""
import math
from typing import Dict, List, Tuple


# 大气稳定度对应的扩散参数 (Pasquill-Gifford)
# σy = a * x^b,  σz = c * x^d
STABILITY_PARAMS = {
    "A": {"a": 0.3658, "b": 0.9031, "c": 0.192,  "d": 1.2604},
    "B": {"a": 0.2751, "b": 0.9031, "c": 0.156,  "d": 1.0857},
    "C": {"a": 0.2090, "b": 0.9031, "c": 0.116,  "d": 0.9615},
    "D": {"a": 0.1471, "b": 0.9031, "c": 0.079,  "d": 0.8855},
    "E": {"a": 0.1046, "b": 0.9031, "c": 0.063,  "d": 0.7990},
    "F": {"a": 0.0722, "b": 0.9031, "c": 0.053,  "d": 0.7002},
}


def gaussian_dispersion(
    release_rate: float,
    wind_speed: float,
    wind_direction: float = 0.0,
    stability: str = "D",
    release_height: float = 0.0,
    distances: List[float] = None,
) -> Dict:
    """
    非重气云高斯扩散模型，考虑风向影响
    
    公式:
    C(x,y,0) = Q / (π * σy * σz * u) * exp(-H²/(2σz²)) * exp(-y²/(2σy²))
    
    参数:
        wind_direction: 风向(度)，0度表示正北方向
    """
    if distances is None:
        distances = [10, 20, 50, 100, 200, 300, 500, 800, 1000, 1500, 2000]

    params = STABILITY_PARAMS.get(stability.upper(), STABILITY_PARAMS["D"])
    u = max(wind_speed, 0.5)
    H = release_height
    
    # 风向转换为弧度
    wind_dir_rad = math.radians(wind_direction)

    concentration_field = []
    max_conc = 0
    max_conc_dist = 0

    for x in distances:
        if x <= 0:
            continue
        sigma_y = params["a"] * (x ** params["b"])
        sigma_z = params["c"] * (x ** params["d"])

        # 轴线浓度
        exp_term = math.exp(-(H ** 2) / (2 * sigma_z ** 2)) if sigma_z > 0 else 0
        C = release_rate / (math.pi * sigma_y * sigma_z * u) * exp_term if (sigma_y * sigma_z) > 0 else 0

        if C > max_conc:
            max_conc = C
            max_conc_dist = x

        # 横向分布 (y方向, 每隔一定距离采样)
        lateral = []
        for y in range(-200, 201, 20):
            Cy = C * math.exp(-(y ** 2) / (2 * sigma_y ** 2)) if sigma_y > 0 else 0
            if Cy > 1e-10:
                # 计算实际坐标（考虑风向）
                real_x = x * math.cos(wind_dir_rad) - y * math.sin(wind_dir_rad)
                real_y = x * math.sin(wind_dir_rad) + y * math.cos(wind_dir_rad)
                lateral.append({
                    "y": y,
                    "concentration": round(Cy * 1e6, 4),
                    "real_x": round(real_x, 2),
                    "real_y": round(real_y, 2)
                })  # 转mg/m³

        concentration_field.append({
            "x": x,
            "centerline_concentration_mg": round(C * 1e6, 4),
            "sigma_y": round(sigma_y, 2),
            "sigma_z": round(sigma_z, 2),
            "lateral": lateral,
        })

    return {
        "model": "gaussian",
        "max_concentration_mg": round(max_conc * 1e6, 4),
        "max_concentration_distance": max_conc_dist,
        "concentration_field": concentration_field,
        "wind_direction": wind_direction,
    }


def heavy_gas_dispersion(
    release_rate: float,
    gas_density: float,
    wind_speed: float,
    wind_direction: float = 0.0,
    ambient_density: float = 1.293,
    release_duration: float = 600,
    distances: List[float] = None,
) -> Dict:
    """
    重气云扩散模型 (简化Box模型)，考虑风向影响
    
    参考: 事故后果模拟设计文档 2.5.2.3
    
    参数:
        wind_direction: 风向(度)，0度表示正北方向
    """
    if distances is None:
        distances = [10, 20, 50, 100, 200, 300, 500, 800, 1000]

    u = max(wind_speed, 0.5)
    g = 9.81
    rho_ratio = gas_density / ambient_density
    wind_dir_rad = math.radians(wind_direction)

    # 初始云团参数
    total_mass = release_rate * release_duration
    V0 = total_mass / gas_density  # 初始体积(m³)
    R0 = (3 * V0 / (4 * math.pi)) ** (1 / 3)  # 等效半径

    # 重力坍塌速度
    g_prime = g * (rho_ratio - 1)
    collapse_velocity = math.sqrt(max(g_prime * R0, 0))

    concentration_field = []
    for x in distances:
        t = x / u if u > 0 else 9999
        # 云团半径随时间增长
        R_t = R0 + collapse_velocity * t * 0.5 + 0.1 * u * t
        # 云团高度随时间降低
        H_t = max(V0 / (math.pi * R_t ** 2), 0.1) if R_t > 0 else V0
        # 中心浓度
        C_center = total_mass / (math.pi * R_t ** 2 * H_t * gas_density) if (R_t * H_t) > 0 else 0
        C_center = min(C_center, 1.0)  # 归一化
        
        # 考虑风向的实际坐标计算
        real_x = x * math.cos(wind_dir_rad)
        real_y = x * math.sin(wind_dir_rad)

        concentration_field.append({
            "x": x,
            "real_x": round(real_x, 2),
            "real_y": round(real_y, 2),
            "cloud_radius": round(R_t, 1),
            "cloud_height": round(H_t, 2),
            "concentration_fraction": round(C_center, 6),
            "concentration_mg": round(C_center * gas_density * 1e6, 2),
        })

    return {
        "model": "heavy_gas_box",
        "total_mass_kg": round(total_mass, 1),
        "initial_radius": round(R0, 2),
        "gravity_spread_velocity": round(collapse_velocity, 2),
        "concentration_field": concentration_field,
        "wind_direction": wind_direction,
    }


def is_heavy_gas(gas_density: float, ambient_density: float = 1.293) -> bool:
    """判断是否为重气 (密度比 > 1)"""
    return gas_density > ambient_density


def leak_rate(
    pressure: float,
    ambient_pressure: float,
    density: float,
    diameter: float,
    discharge_coeff: float = 0.62,
    cp_cv_ratio: float = 1.4,
) -> float:
    """
    泄漏率计算
    参考: 事故后果模拟设计文档 2.5.2.1
    """
    area = math.pi * (diameter / 2) ** 2
    delta_p = pressure - ambient_pressure
    if delta_p <= 0:
        return 0
    # 液体泄漏: Q = Cd * A * sqrt(2 * ρ * ΔP)
    Q = discharge_coeff * area * math.sqrt(2 * density * delta_p)
    return Q

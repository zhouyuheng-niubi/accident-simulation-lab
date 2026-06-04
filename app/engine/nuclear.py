import math
from typing import Dict


def nuclear_blast(yield_kt: float, burst_height: float, burst_type: str = "airburst", thermal_visibility: float = 0.9) -> Dict:
    y = max(yield_kt, 0.1)
    y13 = y ** (1 / 3)
    y41 = y ** 0.41
    optimum_hob = 180.0 * y13
    hob_ratio = burst_height / max(optimum_hob, 1.0)
    height_factor = max(0.45, 1.0 - 0.35 * abs(math.log(max(hob_ratio, 0.2))))
    if burst_type == "surface":
        blast_factor = min(1.15, height_factor + 0.08)
        thermal_factor = 0.72 * thermal_visibility
        fallout_factor = 1.0
    else:
        blast_factor = min(1.2, height_factor)
        thermal_factor = 1.0 * thermal_visibility
        fallout_factor = 0.18

    death_radius = 760 * y13 * blast_factor
    serious_radius = 1200 * y13 * blast_factor
    minor_radius = 1850 * y13 * blast_factor
    property_radius = 2800 * y13 * blast_factor

    thermal_3rd = 1150 * y41 * thermal_factor
    thermal_2nd = 1650 * y41 * thermal_factor
    thermal_1st = 2400 * y41 * thermal_factor

    prompt_radiation_radius = 900 * (y ** 0.19)
    fallout_radius = 0.0
    if burst_type == "surface":
        fallout_radius = 6000 * (y ** 0.52) * max(0.6, thermal_visibility) * fallout_factor

    distances = [500, 1000, 1500, 2000, 3000, 5000, 8000, 12000, 20000, 30000]
    overpressure_at_distances = {}
    heat_flux_at_distances = {}
    for d in distances:
        z = (d / 1000.0) / y13
        dp = 120 / (z ** 3 + 0.1) + 18 / (z ** 1.2 + 0.3)
        overpressure_at_distances[str(d)] = round(max(dp, 0), 2)
        q = 2400 * y / ((d + 100.0) ** 2)
        heat_flux_at_distances[str(d)] = round(max(q * thermal_factor, 0), 2)

    return {
        "yield_kt": round(y, 2),
        "burst_height_m": round(burst_height, 1),
        "tnt_equivalent_kg": round(y * 1_000_000, 0),
        "fireball_diameter": round(150 * y13, 1),
        "flame_height": round(max(120 * y13, burst_height), 1),
        "prompt_radiation_radius": round(prompt_radiation_radius, 1),
        "thermal_1st_degree_radius": round(thermal_1st, 1),
        "thermal_2nd_degree_radius": round(thermal_2nd, 1),
        "thermal_3rd_degree_radius": round(thermal_3rd, 1),
        "fallout_radius": round(fallout_radius, 1),
        "death_radius": round(max(death_radius, thermal_3rd), 1),
        "serious_injury_radius": round(max(serious_radius, thermal_2nd), 1),
        "minor_injury_radius": round(max(minor_radius, thermal_1st), 1),
        "property_damage_radius": round(property_radius, 1),
        "overpressure_at_distances": overpressure_at_distances,
        "heat_flux_at_distances": heat_flux_at_distances,
    }

"""Purlin design calculations for IS 800:2007 checks."""

from __future__ import annotations

import math
from typing import Any

STEEL_E_MPA = 2.0e5


def _classify_component(value: float, limits: tuple[float, float, float]) -> str:
    if value <= limits[0]:
        return "Plastic"
    if value <= limits[1]:
        return "Compact"
    if value <= limits[2]:
        return "Semi-compact"
    return "Slender"


def classify_section(section_props: dict[str, float], fy: float) -> dict[str, Any]:
    """Classify I/channel purlin elements using IS 800 Table 2-style limits."""

    epsilon = math.sqrt(250.0 / fy)
    h = float(section_props.get("h", 0.0))
    bf = float(section_props.get("bf", 0.0))
    tw = max(float(section_props.get("tw", 1.0)), 1e-9)
    tf = max(float(section_props.get("tf", 1.0)), 1e-9)

    outstand = max((bf - tw) / 2.0, 0.0)
    clear_web_depth = max(h - 2.0 * tf, 0.0)
    b_tf = outstand / tf
    d_tw = clear_web_depth / tw

    flange_limits = (9.4 * epsilon, 13.6 * epsilon, 15.7 * epsilon)
    web_limits = (84.0 * epsilon, 105.0 * epsilon, 126.0 * epsilon)
    flange_class = _classify_component(b_tf, flange_limits)
    web_class = _classify_component(d_tw, web_limits)
    order = ["Plastic", "Compact", "Semi-compact", "Slender"]
    overall = max((flange_class, web_class), key=order.index)

    return {
        "epsilon": epsilon,
        "b_tf": b_tf,
        "d_tw": d_tw,
        "flange_class": flange_class,
        "web_class": web_class,
        "overall": overall,
        "limits": {"flange": flange_limits, "web": web_limits},
    }


def run_purlin_design(inp: dict[str, Any]) -> dict[str, Any]:
    """Run gravity, wind, strength, shear, and serviceability checks."""

    span_m = float(inp["span_m"])
    spacing_m = float(inp["spacing_m"])
    slope_deg = float(inp["roof_slope_deg"])
    dead_load = float(inp["dead_load"])
    live_load = float(inp["live_load"])
    wind_pressure = float(inp["wind_pressure"])
    cpe = float(inp["Cp_ext"])
    cpi = float(inp["Cp_int"])
    fy = float(inp["fy"])
    gm0 = float(inp["gm0"])
    section_props = dict(inp["section_props"])
    section_name = str(inp["section_name"])

    theta = math.radians(slope_deg)
    self_weight_kNm = float(section_props.get("weight", 0.0)) * 9.80665 / 1000.0
    dl_line = dead_load * spacing_m + self_weight_kNm
    ll_line = live_load * spacing_m
    wind_line = wind_pressure * (cpe - cpi) * spacing_m

    wz_dl = dl_line * math.cos(theta)
    wz_ll = ll_line * math.cos(theta)
    wy_dl = dl_line * math.sin(theta)
    wy_ll = ll_line * math.sin(theta)
    wz_wind = wind_line
    wy_wind = 0.0

    combos = {
        "LC1: 1.5(DL+LL)": (1.5 * (wz_dl + wz_ll), 1.5 * (wy_dl + wy_ll)),
        "LC2: 1.2(DL+LL+W)": (1.2 * (wz_dl + wz_ll + wz_wind), 1.2 * (wy_dl + wy_ll + wy_wind)),
        "LC3: 0.9DL+1.5W": (0.9 * wz_dl + 1.5 * wz_wind, 0.9 * wy_dl + 1.5 * wy_wind),
    }
    governing_combo, (wz_d_signed, wy_d_signed) = max(
        combos.items(), key=lambda item: abs(item[1][0]) * span_m**2 / 8.0 + abs(item[1][1]) * span_m**2 / 8.0
    )
    wz_d = abs(wz_d_signed)
    wy_d = abs(wy_d_signed)

    mz_kNm = wz_d * span_m**2 / 8.0
    my_kNm = wy_d * span_m**2 / 8.0
    vz_kN = wz_d * span_m / 2.0
    vy_kN = wy_d * span_m / 2.0

    section_class = classify_section(section_props, fy)
    compact = section_class["overall"] in ("Plastic", "Compact")
    z_major = float(section_props.get("Zpx" if compact else "Zxx", 0.0))
    z_minor = float(section_props.get("Zpy" if compact else "Zyy", 0.0))
    mdz_kNm = z_major * fy / (gm0 * 1000.0)
    mdy_kNm = z_minor * fy / (gm0 * 1000.0)

    biaxial_ratio = (my_kNm / mdy_kNm if mdy_kNm else math.inf) + (mz_kNm / mdz_kNm if mdz_kNm else math.inf)
    av_mm2 = float(section_props.get("h", 0.0)) * float(section_props.get("tw", 0.0))
    vd_kN = av_mm2 * fy / (math.sqrt(3.0) * gm0 * 1000.0)

    service_wz_kNm = abs(wz_dl + wz_ll)
    service_wz_Nmm = service_wz_kNm
    span_mm = span_m * 1000.0
    i_major_mm4 = float(section_props.get("Ixx", 0.0)) * 1.0e4
    delta_max_mm = 5.0 * service_wz_Nmm * span_mm**4 / (384.0 * STEEL_E_MPA * i_major_mm4) if i_major_mm4 else math.inf
    delta_limit_mm = span_mm / 180.0

    slender = section_class["overall"] == "Slender"
    biaxial_ok = biaxial_ratio <= 1.0 and not slender
    shear_ok = vz_kN <= vd_kN
    defl_ok = delta_max_mm <= delta_limit_mm
    overall_ok = biaxial_ok and shear_ok and defl_ok

    return {
        **inp,
        "slope_deg": slope_deg,
        "Cpe": cpe,
        "Cpi": cpi,
        "sw_kNm": self_weight_kNm,
        "w_DL": dl_line,
        "w_LL": ll_line,
        "w_wind": wind_line,
        "wz_DL": wz_dl,
        "wz_LL": wz_ll,
        "wy_DL": wy_dl,
        "wy_LL": wy_ll,
        "wz_wind": wz_wind,
        "wy_wind": wy_wind,
        "load_combinations": combos,
        "governing_combo": governing_combo,
        "wz_d": wz_d,
        "wy_d": wy_d,
        "Mz_kNm": mz_kNm,
        "My_kNm": my_kNm,
        "Vz_kN": vz_kN,
        "Vy_kN": vy_kN,
        "section_class": section_class,
        "Mdz_kNm": mdz_kNm,
        "Mdy_kNm": mdy_kNm,
        "biaxial_ratio": biaxial_ratio,
        "biaxial_ok": biaxial_ok,
        "Av_mm2": av_mm2,
        "Vd_kN": vd_kN,
        "shear_ok": shear_ok,
        "delta_max_mm": delta_max_mm,
        "delta_limit_mm": delta_limit_mm,
        "defl_ok": defl_ok,
        "overall_status": "SAFE" if overall_ok else "NOT SAFE",
        "section_name": section_name,
        "section_props": section_props,
        "fy": fy,
        "gm0": gm0,
    }

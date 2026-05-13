"""Streamlit page for roof purlin design as per Indian steel design codes."""

import os
import sys

import pandas as pd
import streamlit as st

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from utils.pdf_report import generate_purlin_pdf
from utils.purlin_calc import run_purlin_design
from utils.sections import ISLB, ISMB, ISMC

st.set_page_config(page_title="Purlin Design | IS 800:2007", page_icon="🏗️", layout="wide")

st.title("🏗️ Purlin Design — IS 800:2007")
st.caption("Loads per IS 875 Parts 1–3 | Strength checks per IS 800:2007 | Section properties from SP 6(1):1964-style tables")

with st.sidebar:
    st.header("Project")
    project_name = st.text_input("Project Name", "Prototype Steel Roof")
    st.markdown("### References")
    st.markdown("- IS 800:2007 Table 2 and Table 4\n- IS 800:2007 Cl. 8.2.1 and 9.3.1.1\n- IS 875 Parts 1, 2 and 3")

st.subheader("Design Inputs")
col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("**Geometry**")
    span = st.number_input("Span L (m)", min_value=1.0, max_value=20.0, value=5.0, step=0.25)
    spacing = st.number_input("Purlin spacing s (m)", min_value=0.5, max_value=5.0, value=1.5, step=0.25)
    slope = st.number_input("Roof slope θ (°)", min_value=0.0, max_value=45.0, value=10.0, step=0.5)

with col2:
    st.markdown("**Loading**")
    dead_load = st.number_input("Dead load excluding purlin self-weight (kN/m²)", min_value=0.05, max_value=3.0, value=0.55, step=0.05)
    live_load = st.number_input("Live load (kN/m²)", min_value=0.0, max_value=2.0, value=0.75, step=0.05)
    wind_pressure = st.number_input("Design wind pressure qd (kN/m²)", min_value=0.05, max_value=3.0, value=0.70, step=0.05)
    cpe = st.number_input("External pressure coefficient Cpe", min_value=-2.0, max_value=2.0, value=-0.80, step=0.05)
    cpi = st.number_input("Internal pressure coefficient Cpi", min_value=-0.50, max_value=0.50, value=0.20, step=0.05)

with col3:
    st.markdown("**Material and Section**")
    fy = st.selectbox("Steel grade fy (MPa)", [250, 345, 410], index=0)
    gm0 = st.number_input("Partial safety factor γm0", min_value=1.00, max_value=1.25, value=1.10, step=0.01)
    section_groups = {"ISMB (medium beam)": ISMB, "ISLB (light beam)": ISLB, "ISMC (channel)": ISMC}
    section_group_name = st.selectbox("Section type", list(section_groups))
    section_map = section_groups[section_group_name]
    section_name = st.selectbox("Section designation", list(section_map), index=min(4, len(section_map) - 1))
    section_props = section_map[section_name]

with st.expander("Section properties", expanded=False):
    st.dataframe(pd.DataFrame([section_props], index=[section_name]), use_container_width=True)

if st.button("▶ Run Purlin Design", type="primary", use_container_width=True):
    st.session_state["purlin_result"] = run_purlin_design(
        {
            "span_m": span,
            "spacing_m": spacing,
            "roof_slope_deg": slope,
            "dead_load": dead_load,
            "live_load": live_load,
            "wind_pressure": wind_pressure,
            "Cp_ext": cpe,
            "Cp_int": cpi,
            "fy": float(fy),
            "gm0": gm0,
            "section_name": section_name,
            "section_props": section_props,
        }
    )
    st.session_state["purlin_project"] = project_name

if "purlin_result" not in st.session_state:
    st.info("Enter the design parameters and click **Run Purlin Design** to generate checks and a PDF report.")
    st.stop()

r = st.session_state["purlin_result"]
if r["overall_status"] == "SAFE":
    st.success(f"✅ {r['overall_status']} — {r['section_name']} is adequate for the selected inputs.")
else:
    st.error(f"❌ {r['overall_status']} — choose a larger section or revise the design inputs.")

metric_cols = st.columns(4)
metric_cols[0].metric("Governing Load Combo", r["governing_combo"])
metric_cols[1].metric("Biaxial Utilisation", f"{100 * r['biaxial_ratio']:.1f}%")
metric_cols[2].metric("Shear Utilisation", f"{100 * r['Vz_kN'] / r['Vd_kN']:.1f}%" if r["Vd_kN"] else "—")
metric_cols[3].metric("Deflection Utilisation", f"{100 * r['delta_max_mm'] / r['delta_limit_mm']:.1f}%")

with st.expander("Step 1 — Load calculation", expanded=True):
    st.markdown(
        f"""
        - Purlin self-weight = **{r['sw_kNm']:.4f} kN/m**.
        - Total dead line load = DL × spacing + self-weight = **{r['w_DL']:.4f} kN/m**.
        - Live line load = LL × spacing = **{r['w_LL']:.4f} kN/m**.
        - Wind line load = qd × (Cpe − Cpi) × spacing = **{r['w_wind']:.4f} kN/m**.
        """
    )
    combo_df = pd.DataFrame(
        [
            {"Load combination": name, "wz,d (kN/m)": vals[0], "wy,d (kN/m)": vals[1]}
            for name, vals in r["load_combinations"].items()
        ]
    )
    st.dataframe(combo_df.set_index("Load combination"), use_container_width=True)

with st.expander("Step 2 — Section classification"):
    cls = r["section_class"]
    st.markdown(
        f"""
        - ε = **{cls['epsilon']:.4f}**.
        - Flange outstand ratio b/tf = **{cls['b_tf']:.2f}** → **{cls['flange_class']}**.
        - Web clear-depth ratio d/tw = **{cls['d_tw']:.2f}** → **{cls['web_class']}**.
        - Overall class = **{cls['overall']}**.
        """
    )

with st.expander("Step 3 — Strength and serviceability checks", expanded=True):
    summary = pd.DataFrame(
        {
            "Check": ["Biaxial bending", "Shear", "Deflection"],
            "Demand": [
                f"Mz={r['Mz_kNm']:.3f} kNm, My={r['My_kNm']:.3f} kNm",
                f"Vz={r['Vz_kN']:.3f} kN",
                f"δ={r['delta_max_mm']:.3f} mm",
            ],
            "Capacity / limit": [
                f"Mdz={r['Mdz_kNm']:.3f} kNm, Mdy={r['Mdy_kNm']:.3f} kNm",
                f"Vd={r['Vd_kN']:.3f} kN",
                f"L/180={r['delta_limit_mm']:.3f} mm",
            ],
            "Utilisation (%)": [
                100 * r["biaxial_ratio"],
                100 * r["Vz_kN"] / r["Vd_kN"] if r["Vd_kN"] else float("inf"),
                100 * r["delta_max_mm"] / r["delta_limit_mm"],
            ],
            "Status": [
                "✅ PASS" if r["biaxial_ok"] else "❌ FAIL",
                "✅ PASS" if r["shear_ok"] else "❌ FAIL",
                "✅ PASS" if r["defl_ok"] else "❌ FAIL",
            ],
        }
    )
    st.dataframe(summary.set_index("Check"), use_container_width=True)

st.subheader("Download Design Report")
pdf_bytes = generate_purlin_pdf(r, project=st.session_state.get("purlin_project", ""))
st.download_button(
    "⬇️ Download PDF Report",
    data=pdf_bytes,
    file_name=f"Purlin_Design_{r['section_name'].replace(' ', '_')}.pdf",
    mime="application/pdf",
    type="primary",
    use_container_width=True,
)

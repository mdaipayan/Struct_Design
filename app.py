"""IS Steel Design Suite landing page."""

from pathlib import Path

import streamlit as st


st.set_page_config(
    page_title="IS Steel Design Suite",
    page_icon="🏗️",
    layout="wide",
    initial_sidebar_state="expanded",
)

PURLIN_PAGE = "pages/1_Purlin_Design.py"

st.markdown(
    """
    <style>
    .block-container {padding-top: 2rem;}
    .suite-hero {
        padding: 2rem;
        border-radius: 1.25rem;
        background: linear-gradient(135deg, #12355b 0%, #1f6f8b 100%);
        color: white;
        margin-bottom: 1.5rem;
    }
    .suite-card {
        min-height: 18rem;
        padding: 1.25rem;
        border: 1px solid #d7dee8;
        border-radius: 1rem;
        background: #ffffff;
        box-shadow: 0 0.25rem 1rem rgba(18, 53, 91, 0.08);
    }
    .suite-card h3 {color: #12355b;}
    .code-pill {
        display: inline-block;
        margin: 0.15rem 0.2rem 0.15rem 0;
        padding: 0.2rem 0.55rem;
        border-radius: 999px;
        background: #eaf2f8;
        color: #12355b;
        font-size: 0.78rem;
        font-weight: 600;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="suite-hero">
      <h1>🏗️ IS Steel Design Suite</h1>
      <p style="font-size:1.15rem;margin-bottom:0;">
        Structural steel member design workflows as per IS 800:2007,
        IS 875 Parts 1–3, and SP 6(1):1964 section properties.
      </p>
    </div>
    """,
    unsafe_allow_html=True,
)

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown(
        """
        <div class="suite-card">
          <h3>Roof Purlin Design</h3>
          <p>Design simply supported steel purlins under gravity and wind actions.</p>
          <ul>
            <li>Load combinations per IS 800:2007 Table 4</li>
            <li>Section classification per IS 800:2007 Table 2</li>
            <li>Biaxial bending, shear, and deflection checks</li>
            <li>Downloadable PDF calculation report</li>
          </ul>
          <span class="code-pill">IS 800</span>
          <span class="code-pill">IS 875</span>
          <span class="code-pill">SP 6</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("Open Purlin Design →", type="primary", use_container_width=True):
        if Path(PURLIN_PAGE).exists():
            st.switch_page(PURLIN_PAGE)
        else:
            st.error("The purlin design page is not available in this build.")

with col2:
    st.markdown(
        """
        <div class="suite-card">
          <h3>Wall Girt Design</h3>
          <p>Upcoming workflow for wall girts supporting cladding under wind and self-weight.</p>
          <ul>
            <li>Wind pressure and suction actions</li>
            <li>Biaxial bending checks</li>
            <li>Serviceability checks</li>
          </ul>
          <span class="code-pill">Planned</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.button("Girt Design Coming Soon", disabled=True, use_container_width=True)

with col3:
    st.markdown(
        """
        <div class="suite-card">
          <h3>Steel Column Design</h3>
          <p>Upcoming workflow for compression and beam-column member checks.</p>
          <ul>
            <li>Buckling curves a–d</li>
            <li>Stress reduction factor checks</li>
            <li>Combined axial and biaxial bending</li>
          </ul>
          <span class="code-pill">Planned</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.button("Column Design Coming Soon", disabled=True, use_container_width=True)

st.divider()
st.caption(
    "IS Steel Design Suite | Educational and professional reference calculations. "
    "Always verify final designs against the latest project specifications and BIS publications."
)

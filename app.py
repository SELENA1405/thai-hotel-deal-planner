"""Thai hotel deal planner.

A Streamlit dashboard for hotel owners and booking-platform market managers,
built on DV_Filled.xlsx (77 provinces x 24 months, Jan 2024 - Dec 2025).
Run with:  streamlit run app.py
"""

import sys
from pathlib import Path

import streamlit as st

# Make core.py importable for the pages in views/, however the app is launched.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import core  # noqa: E402

st.set_page_config(page_title="Thai hotel deal planner", layout="wide",
                   initial_sidebar_state="expanded")
st.markdown(core.CSS, unsafe_allow_html=True)

pages = [
    st.Page("views/home.py", title="Home", default=True),
    st.Page("views/snapshot.py", title="Province snapshot"),
    st.Page("views/calendar.py", title="Promotion calendar"),
    st.Page("views/market.py", title="Market mix"),
    st.Page("views/value.py", title="Value"),
    st.Page("views/benchmark.py", title="Benchmark"),
    st.Page("views/weather.py", title="Weather"),
    st.Page("views/methodology.py", title="Data & methodology"),
]
nav = st.navigation(pages)

# Filters live below the page list and keep their values on every page.
provinces = sorted(core.load_data()["Province"].unique())
with st.sidebar:
    st.selectbox("Your province", provinces, index=provinces.index(core.DEFAULT_PROVINCE),
                 key="province", help="Every page is centred on this province.")
    st.segmented_control("Years", core.YEAR_OPTIONS, default=core.YEAR_OPTIONS[0], key="years")
    st.caption("Months are averaged over the years selected. Sources: Ministry of Tourism and Sports; "
               "Hydro-Informatics Institute; Open Government Data of Thailand (data.go.th).")

nav.run()

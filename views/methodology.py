import pandas as pd
import streamlit as st

import core

c = core.context()

core.page_header("Data & methodology", "Where the numbers come from, how gaps were filled, and what the data "
                                       "cannot answer.")
core.takeaways([
    "**1,848 rows**: all 77 provinces, monthly, January 2024 to December 2025, joined from three public "
    "sources: the Ministry of Tourism and Sports, the Hydro-Informatics Institute and data.go.th.",
    "Only temperatures had gaps (188 rows). They were filled from neighbouring provinces and are usually "
    "within 1 °C of the real reading.",
    "The data shows province-level demand. It cannot price a room or judge one hotel.",
])

k = st.columns(3)
k[0].metric("Province-months", "1,848")
k[1].metric("Temperatures estimated", "188")
k[2].metric("Typical estimate error", "< 1 °C")

st.header("Sources")
core.sources_table()
st.caption("The three datasets were joined by province and month for January 2024 to December 2025.")

st.header("What is in the data")
st.markdown(
    "- **Revenue per visitor** = revenue from visitors × 1,000,000 ÷ total visitors.\n"
    "- **Province figures** in this app are the average of the months in the years chosen in the sidebar.\n"
    "- **Regions** follow the Ministry of Tourism and Sports grouping (Central, Eastern, Southern, Northern "
    "and Northeastern), except that **Bangkok is counted in Central**. The Ministry lists Bangkok as its own "
    "region, but a one-province region cannot be compared with anything, so here it joins the region it "
    "sits in. Region averages are a plain average of provinces, so Bangkok counts as one of 18.")

st.header("How missing temperatures were filled")
st.markdown("Tourism and rainfall were complete and unchanged. Filling with zero or the national average was "
            "rejected, because temperature depends strongly on region and season. A province's neighbours are "
            "the bordering provinces with measured data, weighted equally.")
st.dataframe(pd.DataFrame({
    "Method": ["1. Neighbour offset", "2. Climatological anomaly", "3. Spatial neighbour mean"],
    "Used when": ["One of max / avg / min missing", "Station missed Jan–Jun 2024", "Province has no station"],
    "Rows": [26, 38, 124],
    "Mean abs. error (°C)": [0.90, 0.77, 0.77],
    "RMSE (°C)": [1.13, 1.00, 1.00],
}), hide_index=True, width="stretch")
st.caption("Tested by hiding real values in 14 complete provinces. Estimates are smoother than real readings, "
           "so they understate local extremes. In 9 Krabi rows and Nakhon Nayok in August 2024 the source "
           "readings are inconsistent; they are kept but left out of temperature charts.")
src = c.data["Temperature source"].value_counts().rename_axis("Temperature source").reset_index(name="Rows")
core.table(src, "Rows by temperature source")

st.header("What this data cannot answer")
st.dataframe(pd.DataFrame({
    "Question": ["What price should I set?", "How far ahead do guests book?",
                 "Which countries do foreign guests come from?", "Do festivals and holidays drive peaks?",
                 "How does a district differ from its province?", "Did a past promotion work?"],
    "Why not": ["No room rates", "Monthly totals only", "Foreign visitors are one total",
                "No event calendar", "Province level only", "No campaign records"],
    "What would close the gap": ["Average daily rate data or listing prices", "Platform lead-time data",
                                 "Ministry arrivals by nationality", "A holiday and festival calendar",
                                 "District-level statistics", "A hotel's own before-and-after bookings"],
}), hide_index=True, width="stretch")

st.download_button("Download the province summary (CSV)",
                   c.summary.drop(columns=["low_month_num"]).round(2).to_csv(index=False),
                   file_name=f"province_summary_{c.year_label.replace('–', '-')}.csv", mime="text/csv")

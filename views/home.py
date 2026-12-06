import pandas as pd
import streamlit as st

import core
from core import MONTHS_LONG, deal_window, month_span

c = core.context()
s, prof, me = c.summary, c.prof, c.me

# --- national answers --------------------------------------------------------
rainy = int(s["low_month_num"].between(6, 9).sum())
region_curve = prof.groupby(["Region", "Month"])["occ"].mean().unstack()
region_swing = (region_curve.max(axis=1) - region_curve.min(axis=1)).sort_values()
peak_by_region = region_curve.idxmax(axis=1)
dec_regions = [r for r, m in peak_by_region.items() if m == 12]
other_peaks = {r: MONTHS_LONG[m - 1] for r, m in peak_by_region.items() if m != 12}
other_txt = "; " + ", ".join(f"{r} peaks in {m}" for r, m in other_peaks.items()) if other_peaks else ""

w = c.scope.copy()
w["occ_dev"] = w[core.OCC] - w.groupby("Province")[core.OCC].transform("mean")
w["wet"] = w[core.RAIN] >= w.groupby("Province")[core.RAIN].transform(lambda x: x.quantile(0.75))
rain_gap = w.groupby(["Region", "wet"])["occ_dev"].mean().unstack()
rain_gap = (rain_gap[True] - rain_gap[False]).sort_values()

exposed = int((s["Foreign visitors (% of total)"] >= 50).sum())
nat_foreign = c.scope[core.FOREIGN].sum() / c.scope[core.VISITORS].sum() * 100
top_rpv = s.sort_values("Revenue per visitor (baht)", ascending=False).iloc[0]
med = s["Visitors per month"].median()
day = s[s["Visitors per month"] > med].nsmallest(1, "Guests per visitor").iloc[0]

# --- the chosen province -----------------------------------------------------
low = deal_window(c.my_prof)
gap = me["Peak occupancy (%)"] - c.my_prof[c.my_prof["Month"].isin(low)]["occ"].mean()
thai_led = me["Foreign visitors (% of total)"] < 50
market = (f"Thai travellers ({100 - me['Foreign visitors (% of total)']:.0f}% of visitors)" if thai_led
          else f"foreign travellers ({me['Foreign visitors (% of total)']:.0f}% of visitors)")

# --- page --------------------------------------------------------------------
# Home keeps the narrow, centred column; the other pages use the full width.
st.markdown("<style>.block-container {max-width: 736px; padding-left: 1rem; padding-right: 1rem;}</style>",
            unsafe_allow_html=True)
st.markdown('<div class="home-title">Thai hotel deal planner</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="home-sub">When should hotels run deals, which travellers should they target, and '
    'where does a promotion pay off? Monthly official statistics for all 77 Thai provinces, '
    'January 2024 to December 2025.</div>', unsafe_allow_html=True)

st.info(f"**Short answer: run deals in the rainy season, but check your province.** {rainy} of 77 "
        f"provinces have their lowest month between June and September, yet the deal window, the "
        f"market to target and the value of each visitor differ from province to province.")

k = st.columns(4)
k[0].metric("Provinces", "77")
k[1].metric("Months", "24", help="January 2024 to December 2025")
k[2].metric("Average occupancy", f"{s['Average occupancy (%)'].mean():.1f}%")
k[3].metric("Foreign visitors", f"{nat_foreign:.0f}%", help="Share of all visitors, whole country")

st.divider()
st.header(f"Your province: {c.province}")
st.markdown(
    f"Push deals in **{month_span(low)}**, when occupancy runs about {gap:.0f} points below "
    f"{me['Busiest month']}. Aim campaigns at {market}. Each visitor spends about "
    f"฿{me['Revenue per visitor (baht)']:,.0f}.")
st.page_link("views/snapshot.py", label="Open the province snapshot", icon=":material/arrow_forward:")
st.caption("Change the province in the sidebar; every page follows it.")

st.header("Key findings at a glance")
findings = pd.DataFrame({
    "Question": [
        "Which months are emptiest?",
        "How big is the gap between peak and low season?",
        "Does rain explain the low months?",
        "Should campaigns target Thai or foreign travellers?",
        "Where does each visitor spend the most?",
        "Where do visitors not stay the night?",
    ],
    "Answer": [
        f"**June to September** for {rainy} of 77 provinces. "
        f"{', '.join(dec_regions)} peak in December{other_txt}.",
        f"**Biggest in the {region_swing.index[-1]} region**, about {region_swing.iloc[-1]:.0f} points "
        f"between its best and worst month; smallest in {region_swing.index[0]} "
        f"({region_swing.iloc[0]:.0f} points).",
        f"**Only partly.** Each province's wettest months run {abs(rain_gap.iloc[-1]):.0f}–"
        f"{abs(rain_gap.iloc[0]):.0f} points below its other months; holidays and school terms matter too.",
        f"**Mostly Thai.** Foreign visitors are {nat_foreign:.0f}% nationally, but {exposed} provinces "
        "get half or more of their visitors from abroad.",
        f"**{top_rpv['Province']}**, about ฿{top_rpv['Revenue per visitor (baht)']:,.0f} per visitor. "
        "Spend rises with the share of foreign visitors.",
        f"**{day['Province']}**: only {day['Guests per visitor'] * 100:.0f} of every 100 visitors stay "
        "in paid accommodation, so deals there should sell the overnight stay.",
    ],
})
rows = "\n".join(f"| {i} | {q} | {a} |" for i, (q, a) in enumerate(findings.itertuples(index=False), 1))
st.markdown('<div class="findings">\n\n|   | Question | Answer |\n|---|---|---|\n' + rows + "\n\n</div>",
            unsafe_allow_html=True)

st.divider()
st.header("About the data")
a = st.columns(3)
a[0].metric("Province-months", "1,848")
a[1].metric("Public sources", "3")
a[2].metric("Temperatures estimated", "188", help="Filled from neighbouring provinces; usually within 1 °C")
st.caption("Hotel and visitor statistics from the Ministry of Tourism and Sports, monthly rainfall from the "
           "Hydro-Informatics Institute and monthly temperature by province from data.go.th. Covers "
           "province-level demand, not one hotel's bookings.")
st.page_link("views/methodology.py", label="How the data was cleaned, and what it cannot answer",
             icon=":material/arrow_forward:")

st.header("Explore the dashboard")
cards = [
    ("views/snapshot.py", "Province snapshot", "Low months, peak months and who to market to"),
    ("views/calendar.py", "Promotion calendar", "Every province's low months on one grid"),
    ("views/market.py", "Market mix", "Thai vs foreign visitors by month and province"),
    ("views/value.py", "Value", "Where each visitor spends the most"),
    ("views/benchmark.py", "Benchmark", "A province against its region and similar provinces"),
    ("views/weather.py", "Weather", "How rain and heat relate to occupancy"),
    ("views/methodology.py", "Data & methodology", "Sources, cleaning and limits"),
]
for i in range(0, len(cards), 2):
    cols = st.columns(2)
    for col, (path, label, desc) in zip(cols, cards[i:i + 2]):
        with col.container(border=True):
            st.page_link(path, label=f"**{label}**", icon=":material/arrow_forward:")
            st.caption(desc)

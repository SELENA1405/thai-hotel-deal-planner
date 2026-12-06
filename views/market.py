import plotly.graph_objects as go
import streamlit as st

import core
from core import BLUE, INK_2, MONTHS, MONTHS_LONG, ORANGE, base_layout, show

c = core.context()
s, province, region = c.summary, c.province, c.region

LEVELS = {"province": province, "region": f"{region} region", "all": "All Thailand"}
choice = st.session_state.get("mix_level") or "province"
level = LEVELS[choice]
if choice == "province":
    sub = c.scope[c.scope["Province"] == province]
elif choice == "region":
    sub = c.scope[c.scope["Region"] == region]
else:
    sub = c.scope
mix = sub.groupby("Month")[[core.THAI, core.FOREIGN]].sum() / len(c.years)
mix["share"] = mix[core.FOREIGN] / (mix[core.THAI] + mix[core.FOREIGN]) * 100
hi, lo = mix["share"].idxmax(), mix["share"].idxmin()
exposed = int((s["Foreign visitors (% of total)"] >= 50).sum())
top = s.sort_values("Foreign visitors (% of total)", ascending=False).iloc[0]

core.page_header("Market mix",
                 "Thai and foreign visitors by month, to decide which language and channel a campaign "
                 "uses, and which provinces depend most on visitors from abroad.")
core.takeaways([
    f"Foreign travellers are **{mix.loc[hi, 'share']:.0f}%** of {level}'s visitors in {MONTHS_LONG[hi - 1]} "
    f"but {mix.loc[lo, 'share']:.0f}% in {MONTHS_LONG[lo - 1]}: switch campaign language and channel with "
    "the season.",
    f"**{exposed}** provinces get half or more of their visitors from abroad, and are most exposed if "
    "international arrivals drop.",
    f"{top['Province']} depends most on foreign visitors ({top['Foreign visitors (% of total)']:.0f}%).",
])

left, right = st.columns([3, 2], gap="large")
with left:
    st.subheader("Thai or foreign, month by month")
    st.segmented_control("Show the mix for", list(LEVELS), format_func=LEVELS.get, default="province",
                         key="mix_level")
    fig = go.Figure()
    fig.add_trace(go.Bar(x=MONTHS, y=mix[core.THAI], name="Thai visitors", marker_color=BLUE,
                         hovertemplate="%{y:,.0f} Thai<extra></extra>"))
    fig.add_trace(go.Bar(x=MONTHS, y=mix[core.FOREIGN], name="Foreign visitors", marker_color=ORANGE,
                         text=[f"{v:.0f}%" for v in mix["share"]], textposition="outside",
                         textfont=dict(color=INK_2), hovertemplate="%{y:,.0f} foreign<extra></extra>"))
    base_layout(fig, 380, barmode="stack", bargap=0.25, hovermode="x unified")
    fig.update_traces(marker_line_color="white", marker_line_width=2)
    fig.update_yaxes(title="Visitors per month")
    show(fig)
    st.caption("Label above each bar: foreign share of that month's visitors.")

with right:
    st.subheader("Which provinces depend most on foreign visitors?")
    n = st.slider("Provinces shown", 10, 77, 20, key="fs_n")
    fs = core.top_with_me(s, "Foreign visitors (% of total)", n, province)
    show(core.ranked_bar(fs, "Foreign visitors (% of total)", province, lambda v: f"{v:.0f}%",
                         "<b>%{y}</b><br>%{x:.1f}% foreign<extra></extra>", x_range=[0, 100], ticksuffix="%"))
    st.caption("Foreign visitors as a share of all visitors. Your province is in blue.")

core.table(s[["Province", "Region", "Foreign visitors (% of total)", "Visitors per month"]]
           .sort_values("Foreign visitors (% of total)", ascending=False).round(1))

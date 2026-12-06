import numpy as np
import plotly.graph_objects as go
import streamlit as st

import core
from core import (AXIS, BLUE, COMPARE_COLORS, CONTEXT, GRID, INK, INK_2, ORANGE, base_layout, month_axis,
                  show)

c = core.context()
s, me, my, reg, province, region = c.summary, c.me, c.my_prof, c.region_prof, c.province, c.region

MEASURES = {
    "Occupancy (%)": ("occ", "%", "points"),
    "Visitors per month": ("visitors", "", "visitors"),
    "Revenue per visitor (baht)": ("rpv", "฿", "baht"),
    "Foreign share (%)": ("fshare", "%", "points"),
}

# Similar provinces: closest monthly occupancy shape and level.
occ_wide = c.prof.pivot_table(index="Province", columns="Month", values="occ")
similar = ((occ_wide - occ_wide.loc[province]) ** 2).sum(axis=1).pow(0.5).drop(province).nsmallest(3).index.tolist()

occ_gap = my["occ"].mean() - reg["occ"].mean()
med = s["Visitors per month"].median()
day = s[s["Visitors per month"] > med].nsmallest(8, "Guests per visitor")
my_stay = me["Guests per visitor"] * 100

core.page_header("Benchmark",
                 f"How {province} compares with the {region} region and with provinces that follow a "
                 "similar pattern: evidence a market manager can show a partner hotel.")
core.takeaways([
    f"{province}'s occupancy runs **{abs(occ_gap):.1f} points {'above' if occ_gap >= 0 else 'below'}** the "
    f"{region} average across the year.",
    f"Provinces with the most similar occupancy pattern: {', '.join(similar)}.",
    f"In {day.iloc[0]['Province']}, only **{day.iloc[0]['Guests per visitor'] * 100:.0f} of every 100** "
    "visitors stay in paid accommodation; busy provinces like this are mostly day trips, so deals should "
    f"sell the overnight stay. In {province} it is {my_stay:.0f} of 100.",
])

left, right = st.columns(2, gap="large")
with left:
    st.subheader("Against the region and similar provinces")
    b1, b2 = st.columns([1, 2])
    mlabel = b1.selectbox("Measure", list(MEASURES))
    compare = b2.multiselect("Compare with (up to 3)", [p for p in c.provinces if p != province],
                             default=similar, max_selections=3,
                             help="Defaults are the provinces with the most similar monthly occupancy.")
    col, unit, word = MEASURES[mlabel]
    gap = my[col].mean() - reg[col].mean()
    if word == "points":
        gap_txt = f"{abs(gap):.1f} points"
    elif word == "baht":
        gap_txt = f"฿{abs(gap):,.0f}"
    else:
        gap_txt = f"{abs(gap / reg[col].mean() * 100):.0f}%"

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=reg["Month"], y=reg[col], name=f"{region} average", mode="lines",
                             line=dict(color=CONTEXT, width=4),
                             hovertemplate="%{y:,.1f}<extra>" + f"{region} average</extra>"))
    for p, color in zip(compare, COMPARE_COLORS):
        d = c.prof[c.prof["Province"] == p].sort_values("Month")
        fig.add_trace(go.Scatter(x=d["Month"], y=d[col], name=p, mode="lines", line=dict(color=color, width=2),
                                 hovertemplate="%{y:,.1f}<extra>" + p + "</extra>"))
    fig.add_trace(go.Scatter(x=my["Month"], y=my[col], name=province, mode="lines+markers",
                             line=dict(color=BLUE, width=3), marker=dict(size=8, line=dict(color="white", width=2)),
                             hovertemplate="%{y:,.1f}<extra>" + province + "</extra>"))
    base_layout(fig, 400, hovermode="x unified")
    month_axis(fig)
    if unit == "%":
        fig.update_yaxes(ticksuffix="%")
    elif unit == "฿":
        fig.update_yaxes(tickprefix="฿")
    show(fig)
    st.caption(f"On {mlabel.lower()}, {province} runs {gap_txt} {'above' if gap >= 0 else 'below'} the "
               f"{region} average across the year.")

with right:
    st.subheader("Where do visitors not stay the night?")
    fig = go.Figure()
    rest = s[~s["Province"].isin(day["Province"]) & (s["Province"] != province)]
    hover = ("<b>%{text}</b><br>%{x:,.0f} visitors · %{y:,.0f} guests<br>"
             "%{customdata:.0f} stay per 100<extra></extra>")
    fig.add_trace(go.Scatter(x=rest["Visitors per month"], y=rest["Guests per month"], mode="markers",
                             name="Other provinces", marker=dict(size=9, color=CONTEXT, line=dict(color="white", width=2)),
                             text=rest["Province"], customdata=rest["Guests per visitor"] * 100, hovertemplate=hover))
    for _, r in day.head(4).iterrows():
        fig.add_annotation(x=np.log10(r["Visitors per month"]), y=np.log10(r["Guests per month"]),
                           text=r["Province"], showarrow=True, arrowhead=0, arrowcolor=AXIS, ax=0, ay=28,
                           font=dict(size=11, color=INK_2))
    fig.add_trace(go.Scatter(x=day["Visitors per month"], y=day["Guests per month"], mode="markers",
                             name="Mostly day trips", marker=dict(size=10, color=ORANGE, line=dict(color="white", width=2)),
                             text=day["Province"], customdata=day["Guests per visitor"] * 100, hovertemplate=hover))
    fig.add_trace(go.Scatter(x=[me["Visitors per month"]], y=[me["Guests per month"]], mode="markers+text",
                             name=province, marker=dict(size=13, color=BLUE, line=dict(color="white", width=2)),
                             text=[province], textposition="top center", textfont=dict(color=INK),
                             hovertemplate=f"<b>{province}</b><br>%{{x:,.0f}} visitors · %{{y:,.0f}} guests<extra></extra>"))
    lo, hi = s["Visitors per month"].min() * 0.8, s["Visitors per month"].max() * 1.2
    fig.add_trace(go.Scatter(x=[lo, hi], y=[lo * 0.5, hi * 0.5], mode="lines", name="Half stay overnight",
                             line=dict(color=AXIS, width=1), hoverinfo="skip"))
    base_layout(fig, 480)
    fig.update_xaxes(type="log", dtick=1, title="Visitors per month (log scale)", showgrid=True, gridcolor=GRID)
    fig.update_yaxes(type="log", dtick=1, title="Accommodation guests per month (log scale)")
    show(fig)
    st.caption("Orange: the 8 busier-than-median provinces where the fewest visitors stay overnight (hover for "
               "names). Below the grey line, fewer than half of visitors are counted as accommodation guests.")

core.table(s[["Province", "Region", "Visitors per month", "Guests per month", "Guests per visitor",
              "Average occupancy (%)"]].sort_values("Guests per visitor").round(2))

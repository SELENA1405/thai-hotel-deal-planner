import numpy as np
import plotly.graph_objects as go
import streamlit as st

import core
from core import DIVERGING, MONTHS, base_layout, show

c = core.context()
s, me, province = c.summary, c.me, c.province

rainy = int(s["low_month_num"].between(6, 9).sum())
top = s.sort_values("Seasonal swing (pts)", ascending=False).iloc[0]
steady = s.sort_values("Seasonal swing (pts)").iloc[0]

core.page_header("Promotion calendar",
                 "Every province's months at a glance, coloured by occupancy against that province's own "
                 "yearly average, so low months stand out across the country.")
core.takeaways([
    f"**{rainy} of 77** provinces have their lowest month between June and September: the rainy season "
    "is the national deal window.",
    f"{province} swings **{me['Seasonal swing (pts)']:.0f} points** between its best and worst month, "
    f"#{c.swing_rank} of 77. The bigger the swing, the more a deal is worth.",
    f"{top['Province']} swings most ({top['Seasonal swing (pts)']:.0f} points); {steady['Province']} is the "
    f"steadiest ({steady['Seasonal swing (pts)']:.0f} points), where deals matter least.",
])

left, right = st.columns([3, 2], gap="large")
with left:
    st.subheader("When is each province below its usual level?")
    f1, f2 = st.columns([2, 1])
    regions = sorted(c.data["Region"].unique())
    pick = f1.multiselect("Regions", regions, default=regions)
    sort_by = f2.selectbox("Sort provinces by", ["Region, then swing", "Seasonal swing", "Name"])

    pr = c.prof[c.prof["Region"].isin(pick)].copy()
    pr["dev"] = pr["occ"] - pr.groupby("Province")["occ"].transform("mean")
    grid = pr.pivot_table(index="Province", columns="Month", values="dev")
    occ_grid = pr.pivot_table(index="Province", columns="Month", values="occ")
    info = s.set_index("Province").loc[grid.index]
    if sort_by == "Seasonal swing":
        order = info.sort_values("Seasonal swing (pts)", ascending=False).index
    elif sort_by == "Name":
        order = sorted(grid.index)
    else:
        order = info.sort_values(["Region", "Seasonal swing (pts)"], ascending=[True, False]).index

    if len(grid):
        grid, occ_grid = grid.loc[order], occ_grid.loc[order]
        regions_col = np.repeat(info.loc[order, "Region"].to_numpy(dtype=object)[:, None], 12, 1)
        fig = go.Figure(go.Heatmap(
            z=grid.values, x=MONTHS, y=[f"<b>{p}</b>" if p == province else p for p in order],
            customdata=np.dstack([occ_grid.values, regions_col]),
            colorscale=DIVERGING, zmid=0, zmin=-20, zmax=20, xgap=2, ygap=2,
            colorbar=dict(title=dict(text="pts vs own<br>average", font=dict(size=12)),
                          thickness=12, len=0.35, y=1, yanchor="top"),
            hovertemplate="<b>%{y}</b> · %{customdata[1]}<br>%{x}: %{customdata[0]:.1f}% occupied"
                          "<br>%{z:+.1f} pts vs its own average<extra></extra>",
        ))
        base_layout(fig, max(320, 18 * len(grid) + 80))
        fig.update_yaxes(autorange="reversed", gridcolor="white", tickfont=dict(size=11))
        fig.update_xaxes(side="top")
        show(fig)
        st.caption("Red: below that province's own yearly average (deal window). Blue: above it (hold prices). "
                   "Colours are capped at ±20 points; hover for the exact figure. Your province is in bold.")
    else:
        st.caption("Choose at least one region.")

with right:
    st.subheader("How big is the gap between peak and low season?")
    n = st.slider("Provinces shown", 10, 77, 25, key="swing_n")
    sw = core.top_with_me(s, "Seasonal swing (pts)", n, province)
    show(core.ranked_bar(sw, "Seasonal swing (pts)", province, lambda v: f"{v:.0f}",
                         "<b>%{y}</b><br>%{x:.1f} pts<extra></extra>",
                         title="Busiest month minus lowest month (occupancy points)"))
    st.caption("Your province is in blue.")

core.table(s[["Province", "Region", "Lowest month", "Low occupancy (%)", "Busiest month",
              "Peak occupancy (%)", "Seasonal swing (pts)"]]
           .sort_values("Seasonal swing (pts)", ascending=False).round(1))

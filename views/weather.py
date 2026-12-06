import plotly.graph_objects as go
import streamlit as st

import core
from core import AXIS, BLUE, CONTEXT, GRID, ORANGE, RAIN, TMAX, base_layout, show

c = core.context()
province, region = c.province, c.region

measured_only = st.session_state.get("measured_only", False)
w = c.scope[~c.scope["Temp flagged"]].copy()
if measured_only:
    w = w[~w["Temp estimated"]]
w["occ_dev"] = w[core.OCC] - w.groupby("Province")[core.OCC].transform("mean")
rw = w[w["Region"] == region]
hot_cut = rw[TMAX].quantile(0.75)
hot = rw[rw[TMAX] >= hot_cut]["occ_dev"].mean()

w2 = c.scope.copy()
w2["occ_dev"] = w2[core.OCC] - w2.groupby("Province")[core.OCC].transform("mean")
w2["wet"] = w2[RAIN] >= w2.groupby("Province")[RAIN].transform(lambda x: x.quantile(0.75))
rain = w2.groupby(["Region", "wet"])["occ_dev"].mean().unstack()
rain["gap"] = rain[True] - rain[False]
rain = rain.sort_values("gap")
worst = rain.index[0]

core.page_header("Weather",
                 "Whether rain and heat explain the low months. Estimated temperatures are marked as "
                 "estimates.")
core.takeaways([
    f"Rain costs the **{worst}** region the most: its wettest months run "
    f"{abs(rain.loc[worst, 'gap']):.1f} points below its other months.",
    f"In the {region} region, months above {hot_cut:.0f} °C run **{abs(hot):.1f} points "
    f"{'above' if hot >= 0 else 'below'}** each province's usual occupancy.",
    "Weather explains only part of the low season; holidays and school terms matter as well.",
])

left, right = st.columns(2, gap="large")
with left:
    st.subheader("Rain and occupancy across regions")
    fig = go.Figure(go.Bar(
        x=rain["gap"], y=rain.index, orientation="h",
        marker_color=[BLUE if r == region else CONTEXT for r in rain.index],
        text=[f"{v:+.1f} pts" for v in rain["gap"]], textposition="outside",
        hovertemplate="<b>%{y}</b><br>wettest months: %{x:+.1f} pts vs other months<extra></extra>"))
    base_layout(fig, 300, bargap=0.3)
    fig.update_xaxes(title="Wettest quarter of months vs other months (occupancy points)", showgrid=True,
                     gridcolor=GRID, zeroline=True, zerolinecolor=AXIS,
                     range=[rain["gap"].min() * 1.25, 0.5])
    show(fig)
    st.caption("For each province, occupancy in its wettest quarter of months minus its other months, averaged "
               "by region. Your region is in blue.")

with right:
    st.subheader("Are hot months hurting demand?")
    st.toggle("Measured temperatures only", key="measured_only",
              help="188 rows had temperatures estimated from neighbouring provinces (usually within 1 °C).")
    fig = go.Figure()
    oth = w[w["Region"] != region]
    label = lambda d: d["Province"] + " · " + d["Mon"] + " " + d["Year"].astype(str)
    fig.add_trace(go.Scatter(x=oth[TMAX], y=oth[core.OCC], mode="markers", name="Other regions",
                             marker=dict(size=6, color=CONTEXT, opacity=0.5), text=label(oth),
                             hovertemplate="%{text}<br>%{x:.1f} °C · %{y:.1f}%<extra></extra>"))
    for est, sym, nm in [(False, "circle", f"{region} (measured)"), (True, "circle-open", f"{region} (estimated)")]:
        d = rw[rw["Temp estimated"] == est]
        if len(d):
            fig.add_trace(go.Scatter(x=d[TMAX], y=d[core.OCC], mode="markers", name=nm,
                                     marker=dict(size=8, color=BLUE, symbol=sym,
                                                 line=dict(color=BLUE if est else "white", width=1.5)),
                                     text=label(d), hovertemplate="%{text}<br>%{x:.1f} °C · %{y:.1f}%<extra></extra>"))
    dm = w[w["Province"] == province]
    fig.add_trace(go.Scatter(x=dm[TMAX], y=dm[core.OCC], mode="markers", name=province,
                             marker=dict(size=11, color=ORANGE, line=dict(color="white", width=2)), text=label(dm),
                             hovertemplate="%{text}<br>%{x:.1f} °C · %{y:.1f}%<extra></extra>"))
    base_layout(fig, 460)
    fig.update_xaxes(title="Monthly max temperature", ticksuffix=" °C", showgrid=True, gridcolor=GRID)
    fig.update_yaxes(title="Occupancy", ticksuffix="%")
    show(fig)
    st.caption("Each dot is one province in one month. Open circles: temperature estimated from neighbouring "
               "provinces. 10 source rows with inconsistent readings (9 Krabi, 1 Nakhon Nayok) are left out.")


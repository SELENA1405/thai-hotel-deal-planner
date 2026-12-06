import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import core
from core import (BLUE, CONTEXT, CONTEXT_DARK, INK, INK_2, LOW_BAND, MONTHS, MONTHS_LONG, ORANGE,
                  base_layout, deal_window, month_axis, month_span, show)

c = core.context()
me, my, reg, province, region = c.me, c.my_prof, c.region_prof, c.province, c.region

# --- answers -----------------------------------------------------------------
low = deal_window(my)
gap = me["Peak occupancy (%)"] - my[my["Month"].isin(low)]["occ"].mean()
timing = core.timing_note(my, me["Deal-window dip (pts)"], c.summary["Deal-window dip (pts)"].median())

yo = c.data[c.data["Province"] == province].pivot_table(index="Month", columns="Year", values=core.OCC)
yoy = (yo[2025] - yo[2024]).mean()
same_low = len(set(yo[2024].nsmallest(3).index) & set(yo[2025].nsmallest(3).index))

foreign = me["Foreign visitors (% of total)"]
top_f = my.loc[my["fshare"].idxmax()]
if foreign >= 50:
    market = (f"Market abroad: foreign travellers are **{foreign:.0f}%** of visitors, peaking in "
              f"{MONTHS_LONG[int(top_f['Month']) - 1]}.")
else:
    market = (f"Market to Thai travellers: they are **{100 - foreign:.0f}%** of visitors. The foreign "
              f"share peaks in {MONTHS_LONG[int(top_f['Month']) - 1]} ({top_f['fshare']:.0f}%).")

wet, dry = my.nlargest(3, "rain"), my.nsmallest(3, "rain")
rain_gap = dry["occ"].mean() - wet["occ"].mean()
if rain_gap > 3:
    rain = (f"Rain explains part of it: the three wettest months ({month_span(wet['Month'].tolist())}) "
            f"run **{rain_gap:.0f} points** below the three driest.")
elif rain_gap >= 0:
    rain = (f"Rain explains little: the wettest months run only **{rain_gap:.1f} points** below the "
            "driest, so holidays and school terms matter more.")
else:
    rain = (f"Rain does not explain it: the wettest months are **{-rain_gap:.1f} points busier** than "
            "the driest.")

# --- page --------------------------------------------------------------------
core.page_header(f"{province} snapshot",
                 f"When {province} hotels are emptiest, how this year compares with last, and which "
                 f"travellers to target. {region} region, {c.year_label}.")
core.takeaways([
    f"Push deals in **{month_span(low)}**, when occupancy runs about {gap:.0f} points below "
    f"{me['Busiest month']}." + (f" {timing}" if timing else ""),
    f"2025 ran {abs(yoy):.1f} points {'above' if yoy >= 0 else 'below'} 2024, and {same_low} of the 3 "
    "lowest months were the same both years, so the pattern is safe to plan on." if same_low >= 2 else
    f"2025 ran {abs(yoy):.1f} points {'above' if yoy >= 0 else 'below'} 2024, but the low months moved, "
    "so check both years before planning.",
    market,
    rain,
])

r1 = st.columns(4)
r1[0].metric("Lowest month", me["Lowest month"])
r1[1].metric("Occupancy then", f"{me['Low occupancy (%)']:.1f}%")
r1[2].metric("Busiest month", me["Busiest month"])
r1[3].metric("Occupancy then", f"{me['Peak occupancy (%)']:.1f}%")
r2 = st.columns(4)
r2[0].metric("Seasonal swing", f"{me['Seasonal swing (pts)']:.1f} pts",
             help="Busiest month minus lowest month. Bigger swings mean deals matter more.")
r2[1].metric("Rank by swing", f"#{c.swing_rank} of 77")
r2[2].metric("Foreign visitors", f"{foreign:.0f}%")
r2[3].metric("Spend per visitor", f"฿{me['Revenue per visitor (baht)']:,.0f}",
             help="Revenue from visitors divided by the number of visitors")

# Occupancy by month.
st.header("Which months are lowest?")
fig = go.Figure()
for m in low:
    fig.add_vrect(x0=m - 0.5, x1=m + 0.5, fillcolor=LOW_BAND, line_width=0, layer="below")
fig.add_trace(go.Scatter(x=reg["Month"], y=reg["occ"], name=f"{region} average", mode="lines",
                         line=dict(color=CONTEXT, width=2),
                         hovertemplate="%{y:.1f}%<extra>" + f"{region} average</extra>"))
fig.add_trace(go.Scatter(x=my["Month"], y=my["occ"], name=province, mode="lines+markers",
                         line=dict(color=BLUE, width=2.5),
                         marker=dict(size=8, color=BLUE, line=dict(color="white", width=2)),
                         hovertemplate="%{y:.1f}%<extra>" + province + "</extra>"))
for row, shift in [(my.loc[my["occ"].idxmin()], -16), (my.loc[my["occ"].idxmax()], 16)]:
    fig.add_annotation(x=row["Month"], y=row["occ"], text=f"{row['occ']:.1f}%", showarrow=False,
                       yshift=shift, font=dict(color=INK, size=13))
fig.add_annotation(x=low[1], y=1.0, yref="paper", text="deal window", showarrow=False,
                   font=dict(color="#b3292a", size=12))
base_layout(fig, 360, hovermode="x unified")
month_axis(fig)
fig.update_yaxes(ticksuffix="%")
show(fig)
st.caption(f"Shaded: the deal window, the three months in a row with the lowest hotel occupancy. Grey line: "
           f"average of the {region} region's provinces.")

left, right = st.columns(2, gap="large")
with left:
    # Year over year.
    st.subheader("Is this year like last year?")
    fig = go.Figure()
    for yr, col in [(2024, CONTEXT_DARK), (2025, BLUE)]:
        fig.add_trace(go.Scatter(x=yo.index, y=yo[yr], name=str(yr), mode="lines+markers",
                                 line=dict(color=col, width=2), marker=dict(size=7, color=col),
                                 hovertemplate="%{y:.1f}%<extra>" + str(yr) + "</extra>"))
        fig.add_annotation(x=12, y=yo[yr].iloc[-1], text=str(yr), xanchor="left", xshift=8,
                           showarrow=False, font=dict(color=INK_2))
    base_layout(fig, 320, hovermode="x unified")
    month_axis(fig, range=[0.6, 12.9])
    fig.update_yaxes(ticksuffix="%")
    show(fig)
    st.caption("Occupancy by month, each year shown separately.")

with right:
    # Market mix.
    st.subheader("Who should campaigns target?")
    fig = go.Figure()
    fig.add_trace(go.Bar(x=my["Month"], y=100 - my["fshare"], name="Thai", marker_color=BLUE,
                         hovertemplate="Thai %{y:.0f}%<extra></extra>"))
    fig.add_trace(go.Bar(x=my["Month"], y=my["fshare"], name="Foreign", marker_color=ORANGE,
                         hovertemplate="Foreign %{y:.0f}%<extra></extra>"))
    base_layout(fig, 320, barmode="stack", bargap=0.25, hovermode="x unified")
    fig.update_traces(marker_line_color="white", marker_line_width=2)
    month_axis(fig)
    fig.update_yaxes(ticksuffix="%", range=[0, 100])
    show(fig)
    st.caption("Share of each month's visitors who are Thai or foreign.")

# Rain under occupancy: two panels share the month axis instead of a dual y-axis.
st.header("Does rain explain the low months?")
fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.6, 0.4], vertical_spacing=0.08,
                    subplot_titles=("Occupancy (%)", "Average rainfall (mm)"))
fig.add_trace(go.Scatter(x=my["Month"], y=my["occ"], mode="lines+markers", line=dict(color=BLUE, width=2.5),
                         marker=dict(size=7), hovertemplate="%{y:.1f}%<extra>Occupancy</extra>"), row=1, col=1)
fig.add_trace(go.Bar(x=my["Month"], y=my["rain"], marker_color=CONTEXT, marker_line_color="white",
                     marker_line_width=2, hovertemplate="%{y:.0f} mm<extra>Rain</extra>"), row=2, col=1)
base_layout(fig, 420, showlegend=False, hovermode="x unified")
fig.update_annotations(font=dict(size=13, color=INK_2), x=0, xanchor="left")
month_axis(fig)
show(fig)
overlap = len(set(wet["Month"]) & set(low))
st.caption({0: "None of the 3 wettest months fall in the deal window.",
            3: "All 3 wettest months fall in the deal window."}
           .get(overlap, f"{overlap} of the 3 wettest months fall in the deal window."))

core.table(my.assign(Month=my["Month"].map(lambda m: MONTHS[m - 1]))
           .rename(columns={"occ": "Occupancy (%)", "rain": "Rain (mm)", "tmax": "Max temp (°C)",
                            "visitors": "Visitors", "thai": "Thai visitors", "foreign": "Foreign visitors",
                            "guests": "Accommodation guests", "rpv": "Revenue per visitor (baht)",
                            "fshare": "Foreign share (%)"})
           .drop(columns=["Province", "Region"]).round(1))

import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import core
from core import (BLUE, CONTEXT, GRID, INK_2, LOW_BAND, base_layout, deal_window, month_axis,
                  month_span, show)

c = core.context()
s, me, my, province = c.summary, c.me, c.my_prof, c.province

rr = s.sort_values("Revenue per visitor (baht)", ascending=False).reset_index(drop=True)
rank = int(rr.index[rr["Province"] == province][0]) + 1
lead = rr.iloc[0]

# Same deal window as the snapshot page, compared with the three busiest months.
dw = deal_window(my)
busy = my.nlargest(3, "visitors")["Month"].tolist()
dw_rpv = my[my["Month"].isin(dw)]["rpv"].mean()
busy_rpv = my[my["Month"].isin(busy)]["rpv"].mean()
d = (dw_rpv / busy_rpv - 1) * 100
dw_txt, busy_txt = month_span(dw), month_span(busy)
if d >= 3:
    worth = (f"Deal-window visitors are worth more: in {dw_txt} each spends about **{d:.0f}% more** than in "
             f"the busiest months ({busy_txt}), ฿{dw_rpv:,.0f} vs ฿{busy_rpv:,.0f}. A deal that brings in "
             "extra guests then pays off.")
elif d <= -3:
    worth = (f"Deal-window visitors are worth less: in {dw_txt} each spends about **{-d:.0f}% less** than in "
             f"the busiest months ({busy_txt}), ฿{dw_rpv:,.0f} vs ฿{busy_rpv:,.0f}. Keep discounts shallow.")
else:
    worth = (f"Deal-window visitors are worth about the same: ฿{dw_rpv:,.0f} in {dw_txt} vs "
             f"฿{busy_rpv:,.0f} in the busiest months ({busy_txt}), within **{abs(d):.0f}%**. A deal's value "
             "depends on how many extra guests it brings.")

core.page_header("Value",
                 "How much each visitor spends, by province and by month, to find where a deal brings in "
                 "the most money.")
core.takeaways([
    f"Each visitor to {province} spends about **฿{me['Revenue per visitor (baht)']:,.0f}**, #{rank} of 77. "
    f"{lead['Province']} leads at ฿{lead['Revenue per visitor (baht)']:,.0f}.",
    "Spend rises with the share of foreign visitors, so a deal in a high-foreign province brings in more "
    "baht per guest.",
    worth,
])

left, right = st.columns(2, gap="large")
with left:
    st.subheader("Where does each visitor spend the most?")
    n = st.slider("Provinces shown", 10, 77, 20, key="rpv_n")
    vr = core.top_with_me(s, "Revenue per visitor (baht)", n, province)
    show(core.ranked_bar(vr, "Revenue per visitor (baht)", province, lambda v: f"฿{v:,.0f}",
                         "<b>%{y}</b><br>฿%{x:,.0f} per visitor<extra></extra>",
                         x_range=[0, vr["Revenue per visitor (baht)"].max() * 1.22], tickprefix="฿"))
    st.caption("Revenue from visitors divided by the number of visitors. Your province is in blue.")

with right:
    st.subheader("Does a higher foreign share mean more spend?")
    fig = go.Figure()
    others = s[s["Province"] != province]
    fig.add_trace(go.Scatter(
        x=others["Foreign visitors (% of total)"], y=others["Revenue per visitor (baht)"], mode="markers",
        name="Other provinces", marker=dict(size=9, color=CONTEXT, line=dict(color="white", width=2)),
        text=others["Province"], hovertemplate="<b>%{text}</b><br>%{x:.0f}% foreign · ฿%{y:,.0f}<extra></extra>"))
    fig.add_trace(go.Scatter(
        x=[me["Foreign visitors (% of total)"]], y=[me["Revenue per visitor (baht)"]], mode="markers+text",
        name=province, text=[province], textposition="top center",
        marker=dict(size=13, color=BLUE, line=dict(color="white", width=2)),
        hovertemplate=f"<b>{province}</b><br>%{{x:.0f}}% foreign · ฿%{{y:,.0f}}<extra></extra>"))
    for _, r in rr.head(5).iterrows():
        if r["Province"] != province:
            fig.add_annotation(x=r["Foreign visitors (% of total)"], y=r["Revenue per visitor (baht)"],
                               text=r["Province"], showarrow=False, yshift=12, font=dict(size=11, color=INK_2))
    base_layout(fig, 460, showlegend=False)
    fig.update_xaxes(title="Foreign visitors (% of total)", ticksuffix="%", showgrid=True, gridcolor=GRID)
    fig.update_yaxes(title="Revenue per visitor (log scale)", tickprefix="฿", type="log", dtick=1)
    show(fig)
    st.caption("Each dot is a province. The five highest spenders are labelled.")

st.header("Are deal-window visitors worth less?")
fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.1,
                    subplot_titles=("Visitors per month", "Revenue per visitor (baht)"))
fig.add_trace(go.Bar(x=my["Month"], y=my["visitors"], marker_color=CONTEXT, marker_line_color="white",
                     marker_line_width=2, hovertemplate="%{y:,.0f} visitors<extra></extra>"), row=1, col=1)
fig.add_trace(go.Scatter(x=my["Month"], y=my["rpv"], mode="lines+markers", line=dict(color=BLUE, width=2.5),
                         marker=dict(size=7), hovertemplate="฿%{y:,.0f}<extra></extra>"), row=2, col=1)
# Shapes go on after the traces: Plotly skips subplots that are still empty.
for m in dw:
    fig.add_vrect(x0=m - 0.5, x1=m + 0.5, fillcolor=LOW_BAND, line_width=0, layer="below", row="all", col=1)
base_layout(fig, 440, showlegend=False, hovermode="x unified")
fig.update_annotations(font=dict(size=13, color=INK_2), x=0, xanchor="left")
month_axis(fig)
show(fig)
st.caption("Shaded: the deal window, the three months in a row with the lowest hotel occupancy (the same "
           "months as on the Province snapshot page). It is chosen by occupancy, not by spend. Revenue per "
           "visitor covers all visitor spending, not only rooms.")
core.table(rr[["Province", "Region", "Revenue per visitor (baht)", "Foreign visitors (% of total)",
               "Visitors per month"]].round(0))

"""Shared data, wording helpers and chart styling for the deal planner pages."""

import hashlib
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DATA_FILE = Path(__file__).parent / "DV_Filled.xlsx"
# Cached results are keyed on this file's contents, so editing any helper here
# (not only the cached function itself) throws away results built by old code.
CODE_VERSION = hashlib.md5(Path(__file__).read_bytes()).hexdigest()

# ---------------------------------------------------------------------------
# Palette (validated: blue/orange pass CVD checks; orange is below 3:1 contrast,
# so every chart also has direct labels or a table view).
# ---------------------------------------------------------------------------
BLUE = "#257de0"      # the selected province / main series
ORANGE = "#f47230"    # second series (foreign visitors, highlighted outliers)
AQUA = "#00b894"
YELLOW = "#f2a600"
CONTEXT = "#b5b5b5"   # comparison / background marks
CONTEXT_DARK = "#8a8a8a"
INK = "#191919"
INK_2 = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
LOW_BAND = "rgba(236,70,71,0.09)"
COMPARE_COLORS = [ORANGE, AQUA, YELLOW]
# Diverging: red = below the province's own average (deal window), blue = above.
DIVERGING = [
    [0.0, "#b3292a"], [0.25, "#ec8a8a"], [0.5, "#efefef"],
    [0.75, "#84b9f3"], [1.0, "#1757ac"],
]

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTHS_LONG = ["January", "February", "March", "April", "May", "June", "July",
               "August", "September", "October", "November", "December"]

OCC = "Occupancy rate (%)"
RAIN = "Avg rain (mm)"
TMAX = "Max temperature (°C)"
VISITORS = "Total visitors (persons)"
THAI = "Thai visitors (persons)"
FOREIGN = "Foreign visitors (persons)"
GUESTS = "Accommodation guests (persons)"
REVENUE = "Revenue from visitors (million baht)"
RPV = "Revenue per visitor (baht)"
FSHARE = "Foreign share (%)"

# Where each dataset comes from, as documented for the project.
SOURCES = [
    ("Tourism statistics",
     "Ministry of Tourism and Sports, via the Thailand Government Data Catalog",
     "Occupancy rate; accommodation guests; total, Thai and foreign visitors; revenue (million baht)"),
    ("Rainfall",
     "Hydro-Informatics Institute, via [data.go.th](https://data.go.th) (Spatial rainfall)",
     "Year, month, province ID and name; minimum, maximum and average rainfall"),
    ("Temperature",
     "Open Government Data of Thailand ([data.go.th](https://data.go.th)), temperature by province",
     "Province code and name; maximum, minimum and reported temperature"),
]


def sources_table() -> None:
    """The dataset sources as a wrapped markdown table."""
    rows = "\n".join(f"| **{d}** | {s} | {k} |" for d, s, k in SOURCES)
    st.markdown("| Dataset | Source | Key fields |\n|---|---|---|\n" + rows)


DEFAULT_PROVINCE = "Chiang Mai"
YEAR_OPTIONS = ["Both", "2024", "2025"]

CSS = """
<style>
  .home-title {text-align: center; text-transform: uppercase; font-weight: 700;
               font-size: 2.1rem; line-height: 1.3; margin: .5rem 0 1rem 0;}
  .home-sub {text-align: center; color: #31333f; margin: 0 auto 1.2rem auto; max-width: 760px;}
  .block-container {padding-top: 2.5rem; padding-left: 3rem; padding-right: 3rem;}
  .lede {color: #31333f; margin-bottom: 1rem;}
  .findings table {width: 100%; font-size: .95rem;}
  .findings th {text-align: left;}
</style>
"""


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def load_data() -> pd.DataFrame:
    return _load_data(CODE_VERSION, DATA_FILE.stat().st_mtime)


@st.cache_data(show_spinner="Loading the tourism workbook…")
def _load_data(code_version: str, data_mtime: float) -> pd.DataFrame:
    df = pd.read_excel(DATA_FILE, sheet_name="All Data")
    # The workbook stores revenue per visitor as an Excel formula without a
    # cached value, so it is recomputed here with the documented formula.
    df[RPV] = df[REVENUE] * 1_000_000 / df[VISITORS]
    df[FSHARE] = df[FOREIGN] / df[VISITORS] * 100
    df["Guests per visitor"] = df[GUESTS] / df[VISITORS]
    df["Temp estimated"] = df["Temperature source"].ne("Measured")
    # Source rows where min > avg or max < avg: kept, but left out of temperature charts.
    df["Temp flagged"] = (
        (df["Min temperature (°C)"] > df["Avg temperature (°C)"])
        | (df[TMAX] < df["Avg temperature (°C)"])
    )
    df["Mon"] = df["Month"].map(lambda m: MONTHS[m - 1])
    # The Ministry lists Bangkok as its own one-province region. Comparing a province with
    # its region needs more than one province, so Bangkok is counted in Central here.
    df["Ministry region"] = df["Region"]
    df["Region"] = df["Region"].replace({"Bangkok": "Central"})
    return df


def monthly_profile(df: pd.DataFrame) -> pd.DataFrame:
    """Province x month averages across the chosen years."""
    return df.groupby(["Province", "Region", "Month"], as_index=False).agg(
        occ=(OCC, "mean"), rain=(RAIN, "mean"), tmax=(TMAX, "mean"),
        visitors=(VISITORS, "mean"), thai=(THAI, "mean"), foreign=(FOREIGN, "mean"),
        guests=(GUESTS, "mean"), rpv=(RPV, "mean"), fshare=(FSHARE, "mean"),
    )


def province_summary(prof: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (prov, region), d in prof.groupby(["Province", "Region"]):
        d = d.set_index("Month")
        low_m, high_m = d["occ"].idxmin(), d["occ"].idxmax()
        rows.append({
            "Province": prov, "Region": region,
            "Lowest month": MONTHS_LONG[low_m - 1], "Low occupancy (%)": d["occ"].min(),
            "Busiest month": MONTHS_LONG[high_m - 1], "Peak occupancy (%)": d["occ"].max(),
            "Seasonal swing (pts)": d["occ"].max() - d["occ"].min(),
            "Average occupancy (%)": d["occ"].mean(),
            "Foreign visitors (% of total)": d["fshare"].mean(),
            "Revenue per visitor (baht)": d["rpv"].mean(),
            "Visitors per month": d["visitors"].mean(),
            "Guests per month": d["guests"].mean(),
            "low_month_num": low_m,
            # How far the deal window sits below the province's own yearly average.
            "Deal-window dip (pts)": d["occ"].mean() - window_avg(d.reset_index(), deal_window(d.reset_index())[0]),
        })
    s = pd.DataFrame(rows)
    s["Guests per visitor"] = s["Guests per month"] / s["Visitors per month"]
    return s


def profiles_for(years: tuple[int, ...]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    return _profiles_for(years, CODE_VERSION, DATA_FILE.stat().st_mtime)


@st.cache_data
def _profiles_for(years: tuple[int, ...], code_version: str,
                  data_mtime: float) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    scope = load_data()
    scope = scope[scope["Year"].isin(years)]
    prof = monthly_profile(scope)
    return scope, prof, province_summary(prof)


def context() -> SimpleNamespace:
    """Everything a page needs for the province and years chosen in the sidebar."""
    data = load_data()
    province = st.session_state.get("province", DEFAULT_PROVINCE)
    year_choice = st.session_state.get("years") or YEAR_OPTIONS[0]
    years = (2024, 2025) if year_choice.startswith("Both") else (int(year_choice),)
    scope, prof, summary = profiles_for(years)
    me = summary.set_index("Province").loc[province]
    region = me["Region"]
    my_prof = prof[prof["Province"] == province].sort_values("Month")
    region_prof = (prof[prof["Region"] == region]
                   .groupby("Month", as_index=False)[["occ", "rain", "visitors", "rpv", "fshare"]].mean())
    swing_rank = int(summary["Seasonal swing (pts)"].rank(ascending=False)[summary["Province"] == province].iloc[0])
    return SimpleNamespace(
        data=data, scope=scope, prof=prof, summary=summary, province=province, region=region,
        years=years, year_label="2024–2025 average" if len(years) == 2 else str(years[0]),
        me=me, my_prof=my_prof, region_prof=region_prof, swing_rank=swing_rank,
        provinces=sorted(data["Province"].unique()),
    )


# ---------------------------------------------------------------------------
# Wording helpers: lead with the action, one number per sentence.
# ---------------------------------------------------------------------------
def month_span(months: list[int]) -> str:
    """[7, 8, 9] -> 'July–September'; [3, 9] -> 'March and September'."""
    ms = sorted(months)
    # Treat Dec->Jan as contiguous by rotating to the largest gap.
    if len(ms) > 1:
        gaps = [(ms[(i + 1) % len(ms)] - ms[i]) % 12 for i in range(len(ms))]
        start = (int(np.argmax(gaps)) + 1) % len(ms)
        ms = ms[start:] + ms[:start]
    contiguous = all((ms[i + 1] - ms[i]) % 12 == 1 for i in range(len(ms) - 1))
    names = [MONTHS_LONG[m - 1] for m in ms]
    if len(ms) == 1:
        return names[0]
    if contiguous:
        return f"{names[0]}–{names[-1]}"
    return ", ".join(names[:-1]) + " and " + names[-1]


def deal_window(d: pd.DataFrame, n: int = 3) -> list[int]:
    """The run of n consecutive months (Dec wraps to Jan) with the lowest average occupancy."""
    occ = d.set_index("Month")["occ"].reindex(range(1, 13))
    best = min(range(1, 13), key=lambda s: occ[[(s + k - 1) % 12 + 1 for k in range(n)]].mean())
    return [(best + k - 1) % 12 + 1 for k in range(n)]


def window_avg(d: pd.DataFrame, start: int, n: int = 3) -> float:
    occ = d.set_index("Month")["occ"]
    return occ[[(start + k - 1) % 12 + 1 for k in range(n)]].mean()


def timing_note(d: pd.DataFrame, dip: float, median_dip: float, tol: float = 1.0) -> str | None:
    """A sentence when the dip is shallower than the median province and other months are
    almost as quiet as the deal window; otherwise None."""
    if dip >= median_dip:
        return None
    best = deal_window(d)
    best_avg = window_avg(d, best[0])
    near = [s for s in range(1, 13) if s != best[0] and window_avg(d, s) - best_avg <= tol]
    if not near:
        return None
    windows = {s: [(s + k - 1) % 12 + 1 for k in range(3)] for s in near}
    overlapping = [w for w in windows.values() if set(w) & set(best)]
    stretch = sorted(set(best).union(*overlapping)) if overlapping else best
    if len(stretch) > 3:
        return (f"The dip is shallow ({dip:.1f} points below the yearly average, against {median_dip:.1f} for "
                f"the median province) and occupancy is almost as low across {month_span(stretch)}, so the "
                "exact timing matters little.")
    other = min((w for w in windows.values() if not set(w) & set(best)), key=lambda w: window_avg(d, w[0]))
    return (f"The dip is shallow ({dip:.1f} points below the yearly average) and {month_span(other)} is "
            f"almost as quiet ({window_avg(d, other[0]):.1f}% occupied vs {best_avg:.1f}%), so there are two "
            "deal windows.")


def page_header(title: str, description: str) -> None:
    st.title(title)
    st.markdown(f'<div class="lede">{description}</div>', unsafe_allow_html=True)


def takeaways(items: list[str]) -> None:
    """The blue 'Key takeaways' box at the top of each page."""
    st.info("**Key takeaways**\n\n" + "\n".join(f"- {t}" for t in items))


def plain_md(text: str) -> str:
    """Escape characters Streamlit markdown would otherwise treat as formatting."""
    return text.replace("$", r"\$").replace("~", r"\~")


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------
def base_layout(fig: go.Figure, height: int = 360, **kw) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=40, b=10),
        paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family="'Source Sans Pro', 'Source Sans 3', system-ui, sans-serif",
                  color=INK_2, size=13),
        hoverlabel=dict(bgcolor="white", font_color=INK, bordercolor=AXIS),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0,
                    font=dict(color=INK_2)),
        **kw,
    )
    fig.update_xaxes(showgrid=False, linecolor=AXIS, ticks="", zeroline=False)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor=AXIS)
    return fig


def month_axis(fig: go.Figure, **kw) -> None:
    fig.update_xaxes(tickvals=list(range(1, 13)), ticktext=MONTHS, **kw)


def show(fig: go.Figure) -> None:
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def table(df: pd.DataFrame, label: str = "Show the numbers") -> None:
    with st.expander(label):
        st.dataframe(df, width="stretch", hide_index=True)


def ranked_bar(df: pd.DataFrame, value_col: str, province: str, text_fmt, hover: str,
               x_range: list | None = None, **xaxis) -> go.Figure:
    """Horizontal ranked bars, the chosen province in blue and the rest in grey."""
    df = df.iloc[::-1]
    fig = go.Figure(go.Bar(
        x=df[value_col], y=df["Province"], orientation="h",
        marker_color=[BLUE if p == province else CONTEXT for p in df["Province"]],
        text=[text_fmt(v) for v in df[value_col]], textposition="outside",
        hovertemplate=hover,
    ))
    base_layout(fig, 22 * len(df) + 60, bargap=0.25)
    fig.update_xaxes(showgrid=True, gridcolor=GRID, range=x_range, **xaxis)
    return fig


def top_with_me(df: pd.DataFrame, sort_col: str, n: int, province: str) -> pd.DataFrame:
    """The top n rows by sort_col, plus the chosen province if it is not among them."""
    top = df.sort_values(sort_col, ascending=False).head(n)
    if province not in top["Province"].values:
        top = pd.concat([top, df[df["Province"] == province]])
    return top

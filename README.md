# Thai hotel deal planner

A Streamlit dashboard that turns official Thai tourism statistics into decisions a hotel or a
booking platform can act on: **when demand drops, which travellers to target, and where a
promotion pays off.**

It is built for two audiences:

- **Hotel and accommodation owners**, who want one clear answer for their province: when to
  run deals and who to market to.
- **Booking-platform partner and market managers**, who compare provinces and need evidence to
  show a partner hotel.

## Pages

| Page | What it answers |
|---|---|
| Home | The short answer, key findings at a glance, and a summary for your province |
| Province snapshot | Low and peak months, the deal window, this year vs last, Thai vs foreign mix, rain vs occupancy |
| Promotion calendar | Every province by month, coloured by occupancy against its own average; seasonal swing ranking |
| Market mix | Thai vs foreign visitors by month; provinces most dependent on foreign visitors |
| Value | Revenue per visitor by province and month; whether deal-window visitors are worth less |
| Benchmark | A province against its region and similar provinces; where visitors don't stay overnight |
| Weather | How rain and heat relate to occupancy, with estimated temperatures marked |
| Data & methodology | Sources, how missing temperatures were filled, and what the data cannot answer |

The province and year filters in the sidebar apply to every page.

## Data

`DV_Filled.xlsx` covers all 77 Thai provinces, month by month, January 2024 to December 2025
(1,848 rows).

| Dataset | Source | Key fields |
|---|---|---|
| Tourism statistics | Ministry of Tourism and Sports, via the Thailand Government Data Catalog | Occupancy rate; accommodation guests; total, Thai and foreign visitors; revenue (million baht) |
| Rainfall | Hydro-Informatics Institute, via [data.go.th](https://data.go.th) (Spatial rainfall) | Year, month, province ID and name; minimum, maximum and average rainfall |
| Temperature | Open Government Data of Thailand ([data.go.th](https://data.go.th)), temperature by province | Province code and name; maximum, minimum and reported temperature |

Notes:

- Only temperatures had gaps (188 rows). They were filled from neighbouring provinces with
  documented methods, usually within 1 °C, and each row records how it was filled.
- Revenue per visitor = revenue from visitors × 1,000,000 ÷ total visitors.
- The Ministry lists Bangkok as its own region; the app counts it in Central so every
  province can be compared with a real regional average.
- Visitor counts are visits to each province, not individual people.

## Run it locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

Works with Streamlit 1.51 or newer.

## Project layout

```
app.py          entry point: sidebar filters and page navigation
core.py         data loading, shared calculations, wording helpers, chart styling
views/          one file per page
DV_Filled.xlsx  the cleaned dataset
```

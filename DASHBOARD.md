# Ride Fraud & Performance Dashboard

## Layout

```
┌─────────────────────────────────────────────────────────────────┐
│  SIDEBAR                    │  MAIN CONTENT                       │
│  · Navigation (7 pages)     │  · Title + timestamp                │
│  · Dark/Light mode          │  · KPI cards (Overview)             │
│  · Global filters           │  · Charts / tables per page         │
│  · Refresh data             │  · Download buttons (Data Tables)   │
└─────────────────────────────────────────────────────────────────┘
```

### Pages

| Page | Content |
|------|---------|
| **Overview** | 6 KPI cards, fraud alerts, suspicious vs normal bar, fraud pie |
| **Driver Insights** | Driver search/select, profile metrics, ride history |
| **Fraud Detection** | Bar + pie charts, top suspicious drivers |
| **Revenue Analysis** | Revenue per driver, trend line, top earners, high-fare list |
| **Rapid Activity** | Timeline scatter, frequent rapid drivers table |
| **Data Tables** | Suspicious CSV, performance JSON, valid rides with search/filter/download |
| **Advanced Analytics** | Leaderboard, fraud trend, heatmap, revenue distribution |

### Color coding

- **Green** — Normal rides
- **Red** — Suspicious / high fare
- **Orange** — Rapid activity
- **Blue** — Revenue analytics

## Run

```bash
pip install -r requirements.txt
python main.py          # regenerate CSV/JSON if needed
streamlit run app.py
```

## Module structure

- `app.py` — Streamlit entry point
- `dashboard/data_loader.py` — Loads reports + processes rides
- `dashboard/analytics.py` — KPIs and aggregations
- `dashboard/charts.py` — Plotly figures
- `dashboard/components.py` — KPI cards, theme CSS
- `dashboard/config.py` — Paths and colors

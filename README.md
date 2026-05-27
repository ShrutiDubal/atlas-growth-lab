# Atlas Growth Lab

**Portfolio project by [ShrutiDubal](https://github.com/ShrutiDubal)** — end-to-end marketing measurement for mobile consumer apps.

A consulting-style analytics platform for a fictional mobile entertainment publisher (**Northwind Apps**). Demonstrates how a marketing data scientist builds ETL pipelines, predictive LTV models, marketing mix modeling, UA budget optimization, and self-serve reporting — the full stack behind modern UA and lifecycle measurement.

> Uses **synthetic data** modeled on public mobile UA / retention schemas (Kaggle mobile behavior, MMP export patterns). No API keys or proprietary data required.

## What this demonstrates

| Skill area | Where it shows up |
|------------|-------------------|
| ETL from ad networks, MMPs, CRM | `src/etl.py` → validated `mart_*` tables |
| Predictive LTV (early signals → D180) | Gradient Boosting model, channel pLTV rankings |
| Marketing mix modeling | Adstock transforms, paid + brand channels |
| CRM / lifecycle analytics | Email, push, in-app performance |
| UA budget simulator | pLTV/CAC-driven spend reallocation |
| SQL & cloud warehouse patterns | `sql/example_queries.sql` (BigQuery dialect) |
| Dashboards & stakeholder reporting | Streamlit executive tabs |
| AI-assisted analytics | Natural-language copilot over live metrics |

## Quick start

```bash
cd atlas_growth_lab
pip install -r requirements.txt
python scripts/run_pipeline.py
streamlit run app.py
```

Open `http://localhost:8501`.

## Share with recruiters

1. **Live link** — deploy to [Streamlit Cloud](https://share.streamlit.io) (free, public GitHub repo)
2. **PDF one-pager** — export `docs/EXECUTIVE_BRIEF.md` to PDF (Word, Notion, or [md2pdf](https://www.markdowntopdf.com/))
3. **GitHub** — push repo; link in resume/cover letter

### Deploy to Streamlit Cloud

1. Create public repo: `atlas-growth-lab`
2. Push this folder
3. [share.streamlit.io](https://share.streamlit.io) → New app → main file: `app.py`
4. Live URL: `https://atlas-growth-lab.streamlit.app`

## Project structure

```
atlas_growth_lab/
├── app.py                 # Streamlit dashboard
├── scripts/
│   ├── generate_data.py   # Synthetic ad/MMP/CRM data
│   └── run_pipeline.py    # Full pipeline runner
├── src/
│   ├── etl.py             # Ingest, validate, transform
│   ├── pltv.py            # Predictive LTV model
│   ├── mmm.py             # Marketing mix modeling
│   ├── crm.py               # Lifecycle campaign analytics
│   ├── budget_optimizer.py  # UA spend simulator
│   ├── cohorts.py         # Retention & LTV curves
│   └── analytics_assistant.py
├── data/raw/              # Source exports (generated)
├── data/processed/        # Warehouse marts
├── sql/                   # BigQuery-style queries
└── docs/                  # Executive brief & data dictionary
```

## Key findings (demo narrative)

- **Unity & TikTok** deliver strongest D7 ROAS; Meta scales volume at moderate efficiency
- **pLTV model** achieves strong holdout fit using D1–D7 engagement + channel features
- **MMM** attributes installs to both paid performance and upper-funnel brand
- **UA Simulator** projects revenue uplift from pLTV-optimal channel mix
- **Push CRM** outperforms email on revenue-per-send for lifecycle re-engagement

## Stack

Python · pandas · scikit-learn · SciPy · Plotly · Streamlit

## Note

Fictional **Northwind Apps** data for portfolio demonstration only.

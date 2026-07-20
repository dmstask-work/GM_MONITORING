# Executive Dashboard Monitoring SO & Produksi (Industri Printing)

**Project Code:** PRD-PRINT-001 | **Version:** 1.0.0

## Overview

Executive Dashboard berbasis **Python + Plotly Dash** untuk General Manager perusahaan percetakan multi-regional. Dashboard menyediakan visibilitas end-to-end dari Sales Order (SO) hingga Delivery Order (DO) dengan fokus pada akurasi estimasi lead time dan transparansi antrean produksi.

## Features

- **Business Overview** — Revenue tracking, order pipeline, customer analytics
- **Production Monitoring** — Machine utilization, bottleneck detection, queue visibility
- **Finance & Invoice** — Outstanding invoices, DSO tracking, invoice aging

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Framework | Plotly Dash |
| Data Processing | Pandas |
| Data Source | Google Sheets (gspread) |
| Styling | Dash Bootstrap Components + Custom CSS (Glassmorphism) |
| Caching | Flask-Caching (TTL 300s) |

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Google Sheets Configuration

1. Create a Google Cloud Project and enable the Google Sheets API
2. Create a Service Account and download the JSON key
3. Place the JSON key file as `service_account.json` in the project root
4. Share your Google Sheet with the service account email (viewer access)

### 3. Environment Variables

Edit `.env` file or set environment variables:

| Variable | Description |
|----------|-------------|
| `SPREADSHEET_ID` | Google Sheets ID |
| `SHEET_NAME` | Sheet tab name (default: `CLEAND SO V2`) |
| `GOOGLE_SERVICE_ACCOUNT_JSON` | Path to service account JSON key |
| `CACHE_TTL` | Cache time-to-live in seconds (default: 300) |

### 4. Run Dashboard

```bash
python main.py
```

Dashboard will be available at `http://127.0.0.1:8050`

## Project Structure

```
printing_dashboard/
├── main.py                 # Entry point, layout assembly, routing
├── logic/
│   ├── __init__.py
│   ├── data_loader.py      # Google Sheets authentication & data fetching
│   └── transformations.py  # Data cleaning, KPI calculations, aggregations
├── views/
│   ├── __init__.py
│   ├── navbar.py           # Glassmorphism navigation bar
│   ├── business_overview.py# Tab 1: Business KPIs & visualizations
│   ├── production.py       # Tab 2: Production monitoring
│   └── finance.py          # Tab 3: Finance & invoice tracking
├── assets/
│   ├── style.css           # Glassmorphism styling
│   └── logo.png            # Company logo
├── .env                    # Environment configuration
├── requirements.txt
└── README.md
```

## Performance Target

- Initial page load: **< 8 seconds**
- Cache refresh: every **300-600 seconds**
- Desktop-first (v1.0)

## Milestones

| Sprint | Deliverable | Duration |
|--------|-------------|----------|
| S0 | Setup & data layer | 2 days |
| S1 | Data transformations | 3 days |
| S2 | UI layout & routing | 2 days |
| S3 | Business Overview tab | 3 days |
| S4 | Production tab | 3 days |
| S5 | Finance tab | 3 days |
| S6 | UAT & optimization | 2 days |
| **Total** | | **~18 days** |
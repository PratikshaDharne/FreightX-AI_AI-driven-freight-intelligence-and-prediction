# FreightX AI v2: Charter Intelligence

Intelligent freight forecasting and vessel chartering for dry-bulk cargo bought overseas and delivered to the **East Coast of India**.
FastAPI + MySQL + trained ML models + HTML/CSS/JavaScript frontend in one folder. This v2 uses its own database (`freightx_ai_v2`) and port (**8010**), so it can sit next to your previous project.

## Run it, step by step (with a virtual environment)
1. Install **Python 3.11+** and **MySQL 8** (service running; remember the root password).
2. Open a terminal in this folder (the one containing `Backend`, `Frontend`, `Database`).
3. Create the environment: `python -m venv .venv`
4. Activate it: Windows PowerShell `.venv\Scripts\Activate.ps1` (if blocked: `Set-ExecutionPolicy -Scope Process Bypass`), Windows CMD `.venv\Scripts\activate.bat`, Mac/Linux `source .venv/bin/activate`
5. Install: `python -m pip install --upgrade pip` then `pip install -r requirements.txt`
6. Settings: copy `.env.example` to `.env` (Windows `copy`, Mac/Linux `cp`) and set `DB_PASSWORD`, `JWT_SECRET`, optionally `GROQ_API_KEY`.
7. Create database, tables, owner account: `python -m Database.init_db`
8. Start: `python -m uvicorn Backend.main:app --host 127.0.0.1 --port 8010`
9. Open **http://127.0.0.1:8010**. Owner login = `OWNER_EMAIL` / `OWNER_PASSWORD` from `.env`; sign up for a normal user.
10. Next time: open the folder, activate the venv (step 4), run step 8.

Optional: `python -m Backend.tests.test_acceptance` (server running) runs the 15 acceptance tests; `python -m Backend.ml.train_model --allow-synthetic` retrains.

## Read this first: data honesty
* **All datasets and the shipped models are SYNTHETIC (simulated).** No real freight-rate records could be collected while building this (no internet; per-shipment rates are commercial data). `Datasets for FreightX/DATA_MANIFEST.json` marks every file `synthetic`, every screen and report says so, and **training refuses simulated data unless you pass `--allow-synthetic`**. Accuracy numbers describe the simulation, not real freight.
* To use real data: follow `Datasets for FreightX/README_SCHEMA.md` (sources, columns, how to mark files `real`), then run `python -m Backend.ml.train_model`. Validation (48 checks: schema, ranges, duplicates, month gaps, targets, vessel/port consistency, leakage) runs first and stops on errors.
* There is **no live market feed**. Indicators come from the datasets (which end in 2024-12). A later shipment month carries the latest observation forward and is labelled "estimate from older data".

## What changed in this version
* **Forecast cutoff, no look-ahead:** market features use only data published before the shipment month (BDI, USD/INR, World Bank, ports lag 1 month; UN Comtrade lag 2). Observation dates and staleness are shown for every indicator.
* **Bulk carriers only:** container and multimodal modes are listed as unsupported and rejected with an explanation. Bulk Carrier (Sea) is the default.
* **Recommendation:** compares Handysize/Supramax/Panamax/Capesize x voyage/time/COA, port draft limits, usable capacity, and **multi-lifting alternatives** when cargo exceeds one vessel. Profiles: Lowest cost, Lowest risk, Balanced (configurable weights in `.env`), or Auto (learned policy). Optional inputs: arrival date, budget per tonne, delay-risk limit, cargo grade (recorded only), procurement price (partial landed view and break-even FOB prices from other origins).
* **Calculations:** totals use the unrounded rate x quantity; USD and units are shown everywhere.
* **Uncertainty:** 80% interval by conformalised quantile regression (calibrated on 2023, checked on 2024), shown separately from the delay probability (a calibrated classifier with reported AUC/Brier).
* **Explainability:** exact Shapley values over factor groups; the table states the method and reconciles to the prediction.
* **Evaluation:** chronological split; comparison with historical route x vessel baselines; recommendation quality measured separately (pairwise ranking accuracy); skill is reported even when negative.
* **Home page:** shows the current Indian time and date; from 7 pm to 5 am IST it switches to a night view (black starry sky, moon, a lighthouse on the sea whose beam turns clockwise, ship lights). A small moon/sun button switches views manually (double-click it to return to automatic).
* **New tabs:** Voyage Simulation (cargo loads onto the recommended vessel, sails the route, arrives, success animation), Data Science Lab: a **plain-language edition on the user dashboard** (scorecard with good/fair/weak verdicts, auto-written key findings, "how to read this" notes, glossary, what-if and best-month tools) and the **full technical edition on the owner dashboard** (algorithms, metrics, intervals, diagnostics), Live Maritime News with images and an "Important now" section, Xkai robot-captain logo, realistic ship and ocean home page.

## Layout
```
Backend/   main.py config.py database.py security.py dependencies.py schemas.py seed_owner.py
           routers/ (auth, prediction, rl, chat, news, owner, ds)   services/ (prediction, rl, rag, groq, news, ds, report, owner, ...)
           ml/ (domain, features, generate_datasets, validate_data, train_model, ensemble)   knowledge/rules.md   artifacts/   tests/
Database/  schema.sql init_db.py          Frontend/  index.html auth.html dashboard.html owner.html assets/
Datasets for FreightX/  (synthetic, see README_SCHEMA.md)      EDA/
```

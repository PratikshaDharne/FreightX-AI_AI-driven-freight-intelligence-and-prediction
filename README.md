<p align="center">
  <img src="docs/images/logo.png" alt="FreightX AI logo" width="150"/>
</p>

<h1 align="center">🚢 FreightX AI</h1>

<h3 align="center">AI-Driven Freight Intelligence and Prediction</h3>

<p align="center"><em>Predict freight cost, transit time and delay risk for overseas bulk cargo,<br/>and get the best vessel and charter recommendation, explained in plain numbers.</em></p>

<p align="center">
  <img src="docs/badges/python-hero.svg" alt="Python" height="34"/> <img src="docs/badges/fastapi-hero.svg" alt="FastAPI" height="34"/> <img src="docs/badges/scikit-learn-hero.svg" alt="scikit-learn" height="34"/> <img src="docs/badges/mysql-hero.svg" alt="MySQL" height="34"/> <img src="docs/badges/javascript-hero.svg" alt="JavaScript" height="34"/> <img src="docs/badges/status-hero.svg" alt="Status" height="34"/>
</p>

<p align="center">
  <b>🏷️ Area:</b> Data Science and Machine Learning · Transportation and Maritime Logistics<br/><br/>
  <b>👥 Team:</b> CargoCoders &nbsp;|&nbsp; <b>🎓 Batch:</b> Virtual Python Data Science Batch
</p>

---

## 📑 Table of Contents

1. [Problem Statement](#-problem-statement)
2. [Proposed Solution](#-proposed-solution)
3. [Key Objectives](#-key-objectives)
4. [System Architecture](#-system-architecture)
5. [Tech Stack](#-tech-stack)
6. [Datasets](#-datasets)
7. [Data Processing](#-data-processing)
8. [Models Trained](#-models-trained)
9. [Results](#-results)
10. [Project Structure](#-project-structure)
11. [How to Run](#-how-to-run)
12. [Features Overview](#-features-overview)
13. [Future Scope](#-future-scope)
14. [Conclusion](#-conclusion)
15. [Team](#-team)

---

## 🎯 Problem Statement

India imports coal and other bulk raw materials by sea. A buyer must decide **when** to charter, **which vessel class** to use, **which East Coast port** to deliver to, and **which charter type** to sign. These choices are hard because many uncertain factors move together:

- 📈 **Freight rate volatility**: the Baltic Dry Index (BDI) swings widely
- ⛽ **Fuel and commodity prices** change cargo and voyage cost
- 💱 **Currency risk**: the USD to INR rate affects port charges
- 🌀 **Port congestion and weather**: monsoon (Jun to Sep) and cyclone season (Oct to Dec) cause delays
- 🧮 **Too many combinations**: 4 vessel classes × 3 charter types × 6 ports × 6 origins


## 💡 Proposed Solution

FreightX AI is a full web platform. The user enters a planned shipment and gets a ranked, explained recommendation.

| Part | What it does |
|---|---|
| 💰 **Cost prediction** | Freight rate (USD/tonne) for voyage, time and COA charters, with an 80% range |
| ⏱️ **Operations prediction** | Transit time, time to find a vessel, probability of a 2+ day delay |
| 🏆 **Recommendation engine** | Ranks every feasible vessel and charter under Lowest cost, Lowest risk or Balanced |
| 🔍 **Explainability** | Exact Shapley breakdown of which factors raised or lowered the estimate |
| 🧰 **Decision tools** | What-if lab, month planner, 1 to 6 month forecast, PDF and CSV reports, Xkai chatbot, live news, feedback-driven RL agent |

## 🎯 Key Objectives

- Combine six data sources into one model-ready table
- Predict cost with a calibrated 80% prediction interval
- Respect real constraints: vessel capacity, port draft limits, COA volume rules
- Use only information published *before* the shipment month (no data leakage)
- Explain every prediction in USD per tonne
- Learn from feedback through a safe, owner-approved reinforcement learning update
- Provide a secure multi-user product with an owner console and audit logs
- Be transparent about data provenance and model quality

---

## 🏗️ System Architecture

FreightX AI is built as **four stacked layers**. Each layer talks only to the layer next to it, so modules can be changed independently.

<p align="center">
<img src="docs/images/architecture.png" alt="FreightX AI layered architecture" width="760"/>
</p>

### Offline ML pipeline

<p align="center">
<img src="docs/images/ml-pipeline.png" alt="Offline data and ML pipeline" width="760"/>
</p>

### Layer responsibilities

| Layer | Modules | Responsibility |
|---|---|---|
| 🖥️ **1 Presentation** | `index.html`, `auth.html`, `dashboard.html`, `owner.html` | Browser pages; the dashboard has 12 tabs, the owner console is role-restricted |
| 🔌 **2 API** | 7 FastAPI routers + security | `auth`, `prediction`, `rl`, `chat`, `news`, `ds`, `owner`; JWT tokens and scrypt password hashing |
| ⚙️ **3 Services** | 7 service modules | Market context, prediction and ranking, Shapley explanation, reports, RL agent, Xkai chat, news |
| 🗄️ **4 Data and Models** | MySQL, model bundle, knowledge base, datasets | 10 database tables, `freightx_v2_models.joblib`, `rules.md`, CSV files |

### Request flow of one prediction

```text
User form  ->  API (JWT check)  ->  Data store builds lagged market context
          ->  4 vessels x 3 charters evaluated by the models
          ->  Constraints applied, options ranked, Shapley explanation
          ->  Saved to MySQL  ->  Result, PDF / CSV report back to the browser
```

---

## 🧰 Tech Stack

Everything below is taken from `requirements.txt` and the actual `import` statements in the code.

### Languages and web
<img src="docs/badges/python.svg" alt="Python" height="26"/>
<img src="docs/badges/javascript.svg" alt="JavaScript" height="26"/>
<img src="docs/badges/html5.svg" alt="HTML5" height="26"/>
<img src="docs/badges/css3.svg" alt="CSS3" height="26"/>
<img src="docs/badges/fastapi.svg" alt="FastAPI" height="26"/>
<img src="docs/badges/uvicorn.svg" alt="Uvicorn" height="26"/>

### Data science and machine learning
<img src="docs/badges/scikit-learn.svg" alt="scikit-learn" height="26"/>
<img src="docs/badges/pandas.svg" alt="pandas" height="26"/>
<img src="docs/badges/numpy.svg" alt="NumPy" height="26"/>
<img src="docs/badges/scipy.svg" alt="SciPy" height="26"/>
<img src="docs/badges/matplotlib.svg" alt="Matplotlib" height="26"/>
<img src="docs/badges/joblib.svg" alt="joblib" height="26"/>

### Database, security and reports
<img src="docs/badges/mysql.svg" alt="MySQL" height="26"/>
<img src="docs/badges/pymysql.svg" alt="PyMySQL" height="26"/>
<img src="docs/badges/jwt.svg" alt="JWT" height="26"/>
<img src="docs/badges/reportlab.svg" alt="ReportLab" height="26"/>

### AI assistant and data feeds
<img src="docs/badges/groq.svg" alt="Groq" height="26"/>
<img src="docs/badges/tf-idf.svg" alt="TF-IDF" height="26"/>
<img src="docs/badges/rss.svg" alt="RSS" height="26"/>

### Tooling
<img src="docs/badges/git.svg" alt="Git" height="26"/>
<img src="docs/badges/github.svg" alt="GitHub" height="26"/>

### What each technology is used for

| Technology | Where it is used in the project |
|---|---|
| **Python 3.11+** | All backend, ML and EDA code |
| **FastAPI + Uvicorn** | REST API (`Backend/main.py`, 7 routers); the same server also hosts the website files |
| **Pydantic** (comes with FastAPI) | Request validation in `Backend/schemas.py` |
| **HTML, CSS, JavaScript** (no framework) | Four pages and the scripts in `Frontend/assets/js` (`user-app.js`, `owner-app.js`, `charts.js`, ...) |
| **scikit-learn 1.8.0** | Ridge, ExtraTrees, HistGradientBoosting, quantile regression, isotonic calibration, preprocessing, and `TfidfVectorizer` for the chatbot |
| **pandas, NumPy** | Data loading, feature building, numeric work |
| **joblib** | Saves and loads the trained model file `freightx_v2_models.joblib` |
| **Matplotlib** | Charts in the EDA script (`EDA/run_freight_eda.py`) |
| **SciPy** | Listed in `requirements.txt`; it is a dependency of scikit-learn and is not imported directly by project code |
| **MySQL + PyMySQL** | Stores 10 tables (users, predictions, recommendations, feedback, reward records, RL policy versions, chat messages, news items, news sources, audit logs). SQLite exists only for quick offline tests (`DB_BACKEND=sqlite`) |
| **PyJWT + scrypt** | Login tokens (`TOKEN_HOURS`, default 12) and password hashing with `hashlib.scrypt` (`Backend/security.py`) |
| **ReportLab** | PDF reports (`Backend/services/report_service.py`) |
| **requests** | Fetches RSS maritime news feeds and calls the Groq API |
| **python-dotenv** | Reads settings from `.env` |
| **Groq** (`llama-3.3-70b-versatile`, optional) | Only rewrites answers that Xkai already retrieved from project data; the chatbot works without a key |
| **TF-IDF retrieval** | Xkai finds the right facts in `Backend/knowledge/rules.md` |
| **RSS** | Live maritime news (refreshed every `NEWS_TTL_MINUTES`, default 20) |

> Streamlit, Flask, Docker, React and a deep-learning library are **not** used.

---

## 🗂️ Datasets

### Original collected files (real sources)

Folders in the repository: `Dataset UN Comtrade/`, `DATASET2_worldbank prices/`, `DATASET3_baltic_dry_index/`, `DATASET4_usd_inr_monthly_2018_2024/`, `DATASET5_india_major_ports_coal_traffic_2018_2024/`, `DATASET6_final_freight_forecasting2018_2024/`.

| # | Dataset | Content |
|---|---|---|
| 1 | **UN Comtrade** | India coal imports (HS 2701) by partner country, 2018 to 2024 (7 CSV downloads) |
| 2 | **World Bank prices** | Monthly Brent crude oil and Australian coal prices (the simulated master table also carries coking coal and iron ore columns) |
| 3 | **Baltic Dry Index** | Monthly BDI history |
| 4 | **USD/INR** | Monthly exchange rate (FRED EXINUS) |
| 5 | **Indian major ports** | Monthly coal traffic in million tonnes |
| 6 | **Forecasting base** | Monthly table with monsoon index and port disruption risk |

### Simulated datasets used for training (`Datasets for FreightX/`)

This folder also holds `DATA_MANIFEST.json` and `README_SCHEMA.md`.

| File | Rows |
|---|---|
| `shipments_training_synthetic` | 50,000 |
| `india_major_ports_coal_traffic_monthly` | 504 |
| `comtrade_india_coal_imports_monthly` | 1,008 |
| `bdi_monthly` / `bdi_daily` | 84 / 1,827 |
| `usd_inr_monthly`, `worldbank_commodity_prices_monthly`, `master_freight_forecasting_ready` | 84 each |

> ⚠️ **Honest note:** per-shipment freight rates are commercial data, so the shipped models were trained on a **seeded simulation** (`Backend/ml/generate_datasets.py`). The model card states `data_provenance: synthetic`. Reported accuracy shows how well the pipeline learns the simulated cost structure, **not** accuracy on real freight markets. Training refuses synthetic data unless `--allow-synthetic` is passed.

---

## 🔬 Data Processing

**1. Validation** (`Backend/ml/validate_data.py`): 48 automatic checks, all passing in the shipped report: schema, duplicates, month gaps, value ranges, target validity, vessel-port feasibility and a **leakage test** (market data must come from months before the shipment).

**2. EDA** (`EDA/run_freight_eda.py`): cleaning, missing-value reports, statistics, correlation heatmap. Findings:
- No missing values and no duplicate rows in 42,070 training rows
- Cost correlates most with fuel per tonne (0.73), hire days per tonne (0.68) and BDI (0.51)
- Capesize is cheapest per tonne but slowest to find; Handysize is the most expensive
- Delays peak in cyclone season (38%, 46%, 51% in Oct, Nov, Dec)

**3. Feature engineering** (`Backend/ml/features.py`): **35 features**
- Publication lags (1 month for BDI, FX, prices, ports; 2 months for UN Comtrade)
- Month-on-month change and 3-month trends
- Sine and cosine of month, cyclone and monsoon flags
- Cargo-aware price benchmark (thermal coal, coking coal, iron ore)
- Physics-based features: sea days, utilisation, hire proxy, fuel proxy, hire days per tonne
- One-hot encoding for origin, port, cargo, vessel; standardised numerics

**4. Chronological split:** train **2018 to 2022** · validation **2023** · test **2024**.

<p align="center">
<img src="docs/images/correlation-heatmap.png" alt="Correlation heatmap" width="520"/>
<br/><sub>Correlation heatmap from the EDA step</sub>
</p>

<p align="center">
<img src="docs/images/monthly-freight-rate.png" alt="Monthly freight rate" width="49%"/>
<img src="docs/images/delay-by-month.png" alt="Delay by month" width="49%"/>
</p>

---

## 🤖 Models Trained

| Model | Predicts | Algorithm | Test result (2024) |
|---|---|---|---|
| `voyage` | Voyage-charter rate (USD/t) | Ridge (alpha 3) | R² 0.915 · MAE 2.15 · MAPE 7.5% |
| `tc_cost` | Time-charter all-in cost (USD/t) | Ridge | R² 0.912 · MAE 2.13 |
| `tc_hire` | Daily hire (USD/day) | HistGradientBoosting | R² 0.875 · MAE 1,731 |
| `coa` | COA rate (USD/t) | Ridge | R² 0.906 · MAE 2.17 |
| `transit` | Transit days | ExtraTrees | R² 0.888 · MAE 2.01 days |
| `fixture` | Days to find a vessel | HistGradientBoosting | R² 0.674 · MAE 0.68 days |
| `risk` | P(delay ≥ 2 days) | HistGradientBoosting + isotonic calibration | AUC 0.637 · Brier 0.212 |

Other components:
- **Prediction intervals:** conformalised quantile regression (80% band; 89.4% test coverage for voyage)
- **Explainer:** exact Shapley values over 8 feature groups
- **Benchmark forecaster (1 to 6 months):** Ridge, GradientBoosting, blend, seasonal naive, last value (last value won)
- **RL agent:** LinUCB contextual bandit choosing the ranking profile; policy updates need owner approval and offline validation
- **Xkai assistant:** TF-IDF retrieval over project facts, optional Groq LLM to phrase answers

<p align="center">
<img src="docs/images/model-comparison.png" alt="Model comparison" width="49%"/>
<img src="docs/images/feature-importance.png" alt="Feature importance" width="49%"/>
</p>

---

## 📊 Results

| Measure | Value |
|---|---|
| Training rows | 42,070 (train 29,732 · validation 6,244 · test 6,094) |
| Voyage model | R² 0.915 · MAE 2.15 USD/t · RMSE 2.81 |
| 80% interval coverage | 89.4% voyage · 86.0% time charter · 88.2% COA |
| Skill vs route/vessel average | +57.8% voyage · +57.1% time charter · +55.8% COA |
| Vessel ranking agreement | 95.0% of 8,264 pairs |
| Delay classifier | AUC 0.637 (modest) but well calibrated |
| Benchmark forecast | Last value is best: MAE 4.31 USD/t |
| Data validation | 48 of 48 checks passed |

<p align="center">
<img src="docs/images/forecast-backtest.png" alt="Forecast backtest" width="620"/>
</p>

> These numbers come from the project's saved reports (`Backend/artifacts/model_card.json`, `ds_report.json`) and are based on **simulated data**.

---

## 📁 Project Structure

```text
FreightX-AI/
├── README.md
├── requirements.txt · .env.example · .gitignore · run_project.sh · run_project.bat
├── Freight_Forecasting_Project.docx      # problem brief and plan
├── Backend/
│   ├── main.py                # app start-up, routers, static hosting
│   ├── config.py              # settings from .env
│   ├── database.py            # MySQL / SQLite layer and schema
│   ├── security.py            # scrypt hashing, JWT
│   ├── dependencies.py        # sign-in and owner guards
│   ├── schemas.py             # request models
│   ├── seed_owner.py          # creates the owner account
│   ├── routers/               # auth, prediction, rl, chat, news, ds, owner
│   ├── services/              # prediction, explain, rl, rag, groq, news,
│   │                          # ds, owner, report, data_store, model_loader
│   ├── ml/                    # domain, generate_datasets, validate_data,
│   │                          # features, ensemble, train_model
│   ├── knowledge/rules.md     # facts for the Xkai chatbot
│   ├── artifacts/             # trained model + JSON reports
│   └── tests/                 # test_acceptance.py (15 end-to-end tests)
├── Database/                  # schema.sql, init_db.py
├── Frontend/                  # index, auth, dashboard, owner (.html)
│   └── assets/                # css/, js/, img/
├── EDA/                       # run_freight_eda.py, output_reports/
├── Datasets for FreightX/     # simulated datasets + DATA_MANIFEST.json + README_SCHEMA.md
├── Datasets for FreighX/      # older copy of the dataset folders (typo in name, can be deleted)
└── Dataset UN Comtrade/, DATASET2 ... DATASET6   # original collected files
```

---

## 🚀 How to Run

**Requirements:** Python 3.11+ (3.12 recommended) and a running MySQL server. `Database.init_db` creates the database, the tables and the owner account.

**1. Create a virtual environment and install packages**

```bash
python -m venv venv
# Windows:
.\venv\Scripts\Activate.ps1
# Linux / Mac:
source venv/bin/activate

pip install -r requirements.txt
```

**2. Configure settings.** Copy `.env.example` to `.env` (project root) and edit it. At minimum set the MySQL password and a long `JWT_SECRET`:

```env
DB_BACKEND=mysql
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=freightx_ai_v2
JWT_SECRET=put-a-long-random-string-here
TOKEN_HOURS=12
OWNER_EMAIL=owner@freightx.ai
OWNER_PASSWORD=Owner@12345
OWNER_NAME=FreightX Owner
GROQ_API_KEY=                          # optional, enables Xkai LLM wording
GROQ_MODEL=llama-3.3-70b-versatile
W_COST=0.5                             # Balanced profile weights (must add up to 1)
W_TIME=0.2
W_RISK=0.3
RISK_COST_TOLERANCE=0.25
RL_EPSILON=0.25
RL_MIN_SAMPLES=30
RL_MIN_IMPROVEMENT=0.01
NEWS_TTL_MINUTES=20
```

**3. Start the application**

```bash
python -m Database.init_db
python -m uvicorn Backend.main:app --host 127.0.0.1 --port 8010
# or: bash run_project.sh   (Windows: run_project.bat)
```

Open **http://127.0.0.1:8010**. Register to use the user dashboard, or sign in with the owner credentials for the owner console. Health check: `/health`.

**Optional commands**

```bash
python EDA/run_freight_eda.py                          # regenerate EDA reports
python -m Backend.ml.generate_datasets                 # regenerate simulated data
python -m Backend.ml.train_model --allow-synthetic     # retrain models
python -m Backend.tests.test_acceptance                # run the 15 acceptance tests (server must be running)
```

> 🔒 Change the default owner password and JWT secret before any shared deployment.
> 📌 `scikit-learn==1.8.0` is pinned because the shipped model file was trained with it.

---

## 🎯 Prediction Module (core of the project)

**What the user enters** (dashboard tab *Freight Cost Predictor*):

| Field | Meaning |
|---|---|
| Origin, destination port, distance (nm) | One of 6 origins and 6 East Coast ports (Paradip, Visakhapatnam, Krishnapatnam, Gangavaram, Haldia, Chennai/Ennore) |
| Cargo type | Thermal coal, Coking coal or Other dry bulk |
| Tonnage (t) and annual volume (t) | Size of this shipment and yearly total (needed for COA) |
| Vessel type, charter type | The user's own pick, compared against the recommendation |
| Shipment month | Used for seasonality and the lagged market data |
| Profile | Lowest cost, Lowest risk, Balanced or Auto (the RL agent chooses) |
| BDI, USD/INR | Optional market overrides |
| Optional limits | Required arrival date, max budget (USD/t), max delay risk (%), cargo grade, procurement price |

**What happens next:** the system builds market context using only data published before the shipment month, scores 4 vessels × 3 charter types (Voyage, Time, COA) with the trained models, removes infeasible options (port size limit, more than 4 liftings, COA with fewer than 3 liftings a year), applies the user's limits, ranks the rest by the chosen profile, and returns cost with an 80% range, transit days, delay risk, badges, a Shapley explanation and warnings.

---

## ✨ Features Overview

<img src="docs/images/xkai-logo.png" align="right" width="90" alt="Xkai assistant"/>

**User dashboard (12 tabs):** Overview · Freight Cost Predictor · Voyage Simulation · Analytics · Prediction History · Agent and Learning · Xkai Assistant · Data Science Lab · Live Maritime News · Model Insights · Profile and Settings · Help

**Owner console:** user management, dataset information, data science lab, model monitoring, RL statistics and policy updates, logs and configuration

- 💰 Predict cost, transit time and delay risk with an 80% range
- 🏷️ Compare all options with badges: Lowest cost, Fastest, Lowest risk, Quickest to fix
- 🔍 Understand each estimate with the Shapley factor table
- 📄 Download PDF and CSV reports with a data-lineage footer
- 💬 Ask Xkai and read live maritime news
- 🧠 Give feedback so the recommendation policy can improve under owner control

### Strengths and limitations

| ✅ Strengths | ⚠️ Limitations |
|---|---|
| Leakage-safe, time-based evaluation | Models trained on simulated shipment data |
| Calibrated intervals, exact explanations | Data ends December 2024 and is carried forward |
| Honest baselines | Bulk cargo only; no container or multimodal |
| Constraint-aware recommendations | Port draft limits are simplified assumptions |
| Secure, auditable multi-user system | Delay classifier is modest (AUC 0.64) |

---

## 🔭 Future Scope

- **Real data:** obtain real fixture and charter records, retrain, and re-measure every metric
- **Live feeds:** real-time BDI, bunker prices, FX and port congestion
- **Advanced time series:** ARIMA, Prophet, LSTM or temporal transformers
- **Richer optimisation:** charter timing, multi-port planning, demurrage and insurance
- **Port intelligence:** AIS waiting times and weather data for cyclone and monsoon risk
- **Model operations:** drift monitoring, scheduled retraining, model registry
- **Scenario simulation:** Suez or Red Sea closure, sudden BDI spikes
- **Deployment:** Docker, HTTPS, rate limiting, managed cloud database
- **Wider scope:** more commodities and West Coast ports

## 🏁 Conclusion

FreightX AI turns scattered market and operational data into a practical decision tool for overseas bulk-cargo procurement. The team built the full chain: data preparation, validation, EDA, leakage-safe features, seven prediction models with calibrated intervals, exact explanations, a constraint-aware recommender, a safe reinforcement learning loop, a retrieval-based assistant and a secure web application with reporting. With real freight records and live feeds, the same pipeline can be retrained without redesign.

---

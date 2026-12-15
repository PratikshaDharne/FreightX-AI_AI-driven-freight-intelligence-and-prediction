<div align="center">
<img src="docs/images/logo.png" alt="FreightX AI logo" width="150"/>
🚢 FreightX AI
AI-Driven Freight Intelligence and Prediction
Predict freight cost, transit time and delay risk for overseas bulk cargo, and get the best vessel and charter recommendation, explained in plain numbers.
<br/>
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-1.8.0-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-Database-4479A1?style=for-the-badge&logo=mysql&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-Frontend-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)
![Status](https://img.shields.io/badge/Status-Prototype-8A2BE2?style=for-the-badge)
🏷️ Area: Data Science and Machine Learning · Transportation and Maritime Logistics
👥 Team: CargoCoders · 🎓 Batch: Virtual Python Data Science Batch
</div>
---
📑 Table of Contents
Problem Statement
Proposed Solution
Key Objectives
System Architecture
Tech Stack
Datasets
Data Processing
Models Trained
Results
Project Structure
How to Run
Features Overview
Future Scope
Conclusion
Team
---
🎯 Problem Statement
India imports coal and other bulk raw materials by sea. A buyer must decide when to charter, which vessel class to use, which East Coast port to deliver to, and which charter type to sign. These choices are hard because many uncertain factors move together:
📈 Freight rate volatility: the Baltic Dry Index (BDI) swings widely
⛽ Fuel and commodity prices change cargo and voyage cost
💱 Currency risk: the USD to INR rate affects port charges
🌀 Port congestion and weather: monsoon (Jun to Sep) and cyclone season (Oct to Dec) cause delays
🧮 Too many combinations: 4 vessel classes × 3 charter types × 6 ports × 6 origins
> Reference: **SIH26006**, Ministry of Steel, SAIL: *an intelligent freight forecasting model for optimised vessel chartering and bulk cargo procurement from overseas to the East Coast of India.*
💡 Proposed Solution
FreightX AI is a full web platform. The user enters a planned shipment and gets a ranked, explained recommendation.
Part	What it does
💰 Cost prediction	Freight rate (USD/tonne) for voyage, time and COA charters, with an 80% range
⏱️ Operations prediction	Transit time, time to find a vessel, probability of a 2+ day delay
🏆 Recommendation engine	Ranks every feasible vessel and charter under Lowest cost, Lowest risk or Balanced
🔍 Explainability	Exact Shapley breakdown of which factors raised or lowered the estimate
🧰 Decision tools	What-if lab, month planner, 1 to 6 month forecast, PDF and CSV reports, Xkai chatbot, live news, feedback-driven RL agent
🎯 Key Objectives
Combine six data sources into one model-ready table
Predict cost with a calibrated 80% prediction interval
Respect real constraints: vessel capacity, port draft limits, COA volume rules
Use only information published before the shipment month (no data leakage)
Explain every prediction in USD per tonne
Learn from feedback through a safe, owner-approved reinforcement learning update
Provide a secure multi-user product with an owner console and audit logs
Be transparent about data provenance and model quality
---
🏗️ System Architecture
FreightX AI is built as four stacked layers. Each layer talks only to the layer next to it, so modules can be changed independently.
<div align="center">
<img src="docs/images/architecture.png" alt="FreightX AI layered architecture" width="760"/>
</div>
Architecture as a diagram (Mermaid)
```mermaid
flowchart TB
    U([👤 End User]):::actor --> FE
    O([🛡️ Owner / Admin]):::actor --> FE

    subgraph L1["1 · PRESENTATION"]
        FE["Landing · Auth · User Dashboard (12 tabs) · Owner Console<br/>HTML + CSS + JavaScript"]
    end

    subgraph L2["2 · API LAYER (FastAPI)"]
        direction LR
        R1[auth] ~~~ R2[prediction] ~~~ R3[rl] ~~~ R4[chat] ~~~ R5[news] ~~~ R6[ds] ~~~ R7[owner]
        SEC["🔐 JWT + scrypt · role guard"]
    end

    subgraph L3["3 · SERVICES"]
        direction LR
        S1[Data Store<br/>Market Context] ~~~ S2[Prediction<br/>& Ranking] ~~~ S3[Explain<br/>Shapley] ~~~ S4[Reports<br/>PDF/CSV] ~~~ S5[RL Agent<br/>LinUCB] ~~~ S6[Xkai<br/>RAG] ~~~ S7[News<br/>Reader]
    end

    subgraph L4["4 · DATA AND MODELS"]
        direction LR
        D1[(MySQL<br/>10 tables)] ~~~ D2[[Model bundle<br/>.joblib]] ~~~ D3[Knowledge base<br/>rules.md] ~~~ D4[Datasets<br/>CSV]
    end

    EXT1[📰 RSS feeds]:::ext
    EXT2[🧠 Groq LLM<br/>optional]:::ext

    FE -->|REST + JWT| L2
    L2 -->|function calls| L3
    L3 -->|read / write| L4
    S7 -.-> EXT1
    S6 -.-> EXT2

    classDef actor fill:#ffffff,stroke:#10243A,stroke-width:2px,color:#10243A
    classDef ext fill:#9a8bb5,stroke:#6b4e9b,color:#ffffff
    style L1 fill:#e8edf3,stroke:#10243A
    style L2 fill:#e3f1f6,stroke:#176B87
    style L3 fill:#e5f4f0,stroke:#1f7a6d
    style L4 fill:#efe9f7,stroke:#6b4e9b
```
Offline ML pipeline
<div align="center">
<img src="docs/images/ml-pipeline.png" alt="Offline data and ML pipeline" width="760"/>
</div>
Layer responsibilities
Layer	Modules	Responsibility
🖥️ 1 Presentation	`index.html`, `auth.html`, `dashboard.html`, `owner.html`	Browser pages; the dashboard has 12 tabs, the owner console is role-restricted
🔌 2 API	7 FastAPI routers + security	`auth`, `prediction`, `rl`, `chat`, `news`, `ds`, `owner`; JWT tokens and scrypt password hashing
⚙️ 3 Services	7 service modules	Market context, prediction and ranking, Shapley explanation, reports, RL agent, Xkai chat, news
🗄️ 4 Data and Models	MySQL, model bundle, knowledge base, datasets	10 database tables, `freightx_v2_models.joblib`, `rules.md`, CSV files
Request flow of one prediction
```text
User form  ->  API (JWT check)  ->  Data store builds lagged market context
          ->  4 vessels x 3 charters evaluated by the models
          ->  Constraints applied, options ranked, Shapley explanation
          ->  Saved to MySQL  ->  Result, PDF / CSV report back to the browser
```
---
🧰 Tech Stack
Languages and web
![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=flat-square&logo=javascript&logoColor=black)
![HTML5](https://img.shields.io/badge/HTML5-E34F26?style=flat-square&logo=html5&logoColor=white)
![CSS3](https://img.shields.io/badge/CSS3-1572B6?style=flat-square&logo=css3&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![Uvicorn](https://img.shields.io/badge/Uvicorn-2F6F9F?style=flat-square)
Data science and machine learning
![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?style=flat-square&logo=scikitlearn&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?style=flat-square&logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-013243?style=flat-square&logo=numpy&logoColor=white)
![SciPy](https://img.shields.io/badge/SciPy-8CAAE6?style=flat-square&logo=scipy&logoColor=white)
![Matplotlib](https://img.shields.io/badge/Matplotlib-11557C?style=flat-square)
![joblib](https://img.shields.io/badge/joblib-5C5C5C?style=flat-square)
Database, security and reports
![MySQL](https://img.shields.io/badge/MySQL-4479A1?style=flat-square&logo=mysql&logoColor=white)
![PyMySQL](https://img.shields.io/badge/PyMySQL-336791?style=flat-square)
![JWT](https://img.shields.io/badge/JWT-000000?style=flat-square&logo=jsonwebtokens&logoColor=white)
![ReportLab](https://img.shields.io/badge/ReportLab-PDF-C0392B?style=flat-square)
AI assistant and data feeds
![Groq](https://img.shields.io/badge/Groq-llama--3.3--70b-F55036?style=flat-square)
![TF-IDF](https://img.shields.io/badge/TF--IDF-Retrieval-6B4E9B?style=flat-square)
![RSS](https://img.shields.io/badge/RSS-Maritime%20News-FFA500?style=flat-square&logo=rss&logoColor=white)
Tooling
![Git](https://img.shields.io/badge/Git-F05032?style=flat-square&logo=git&logoColor=white)
![GitHub](https://img.shields.io/badge/GitHub-181717?style=flat-square&logo=github&logoColor=white)
![VS Code](https://img.shields.io/badge/VS%20Code-007ACC?style=flat-square&logo=visualstudiocode&logoColor=white)
---
🗂️ Datasets
Original collected files (real sources)
#	Dataset	Content
1	UN Comtrade	India coal imports (HS 2701) by partner country, 2018 to 2024
2	World Bank prices	Monthly crude oil and Australian coal prices
3	Baltic Dry Index	Monthly BDI history
4	USD/INR	Monthly exchange rate (FRED EXINUS)
5	Indian major ports	Monthly coal traffic in million tonnes
6	Forecasting base	Monthly table with monsoon index and port disruption risk
Simulated datasets used for training (`Datasets for FreightX/`)
File	Rows
`shipments_training_synthetic`	50,000
`india_major_ports_coal_traffic_monthly`	504
`comtrade_india_coal_imports_monthly`	1,008
`bdi_monthly` / `bdi_daily`	84 / 1,827
`usd_inr_monthly`, `worldbank_commodity_prices_monthly`, `master_freight_forecasting_ready`	84 each
> ⚠️ **Honest note:** per-shipment freight rates are commercial data, so the shipped models were trained on a **seeded simulation** (`Backend/ml/generate_datasets.py`). The model card states `data_provenance: synthetic`. Reported accuracy shows how well the pipeline learns the simulated cost structure, **not** accuracy on real freight markets. Training refuses synthetic data unless `--allow-synthetic` is passed.
---
🔬 Data Processing
1. Validation (`Backend/ml/validate_data.py`): 48 automatic checks, all passing in the shipped report: schema, duplicates, month gaps, value ranges, target validity, vessel-port feasibility and a leakage test (market data must come from months before the shipment).
2. EDA (`EDA/run_freight_eda.py`): cleaning, missing-value reports, statistics, correlation heatmap. Findings:
No missing values and no duplicate rows in 42,070 training rows
Cost correlates most with fuel per tonne (0.73), hire days per tonne (0.68) and BDI (0.51)
Capesize is cheapest per tonne but slowest to find; Handysize is the most expensive
Delays peak in cyclone season (38%, 46%, 51% in Oct, Nov, Dec)
3. Feature engineering (`Backend/ml/features.py`): 35 features
Publication lags (1 month for BDI, FX, prices, ports; 2 months for UN Comtrade)
Month-on-month change and 3-month trends
Sine and cosine of month, cyclone and monsoon flags
Cargo-aware price benchmark (thermal coal, coking coal, iron ore)
Physics-based features: sea days, utilisation, hire proxy, fuel proxy, hire days per tonne
One-hot encoding for origin, port, cargo, vessel; standardised numerics
4. Chronological split: train 2018 to 2022 · validation 2023 · test 2024.
<div align="center">
<img src="docs/images/correlation-heatmap.png" alt="Correlation heatmap" width="520"/>
<br/><sub>Correlation heatmap from the EDA step</sub>
</div>
<div align="center">
<img src="docs/images/monthly-freight-rate.png" alt="Monthly freight rate" width="49%"/>
<img src="docs/images/delay-by-month.png" alt="Delay by month" width="49%"/>
</div>
---
🤖 Models Trained
Model	Predicts	Algorithm	Test result (2024)
`voyage`	Voyage-charter rate (USD/t)	Ridge (alpha 3)	R² 0.915 · MAE 2.15 · MAPE 7.5%
`tc_cost`	Time-charter all-in cost (USD/t)	Ridge	R² 0.912 · MAE 2.13
`tc_hire`	Daily hire (USD/day)	HistGradientBoosting	R² 0.875 · MAE 1,731
`coa`	COA rate (USD/t)	Ridge	R² 0.906 · MAE 2.17
`transit`	Transit days	ExtraTrees	R² 0.888 · MAE 2.01 days
`fixture`	Days to find a vessel	HistGradientBoosting	R² 0.674 · MAE 0.68 days
`risk`	P(delay ≥ 2 days)	HistGradientBoosting + isotonic calibration	AUC 0.637 · Brier 0.212
Other components:
Prediction intervals: conformalised quantile regression (80% band; 89.4% test coverage for voyage)
Explainer: exact Shapley values over 8 feature groups
Benchmark forecaster (1 to 6 months): Ridge, GradientBoosting, blend, seasonal naive, last value (last value won)
RL agent: LinUCB contextual bandit choosing the ranking profile; policy updates need owner approval and offline validation
Xkai assistant: TF-IDF retrieval over project facts, optional Groq LLM to phrase answers
<div align="center">
<img src="docs/images/model-comparison.png" alt="Model comparison" width="49%"/>
<img src="docs/images/feature-importance.png" alt="Feature importance" width="49%"/>
</div>
---
📊 Results
Measure	Value
Training rows	42,070 (train 29,732 · validation 6,244 · test 6,094)
Voyage model	R² 0.915 · MAE 2.15 USD/t · RMSE 2.81
80% interval coverage	89.4% voyage · 86.0% time charter · 88.2% COA
Skill vs route/vessel average	+57.8% voyage · +57.1% time charter · +55.8% COA
Vessel ranking agreement	95.0% of 8,264 pairs
Delay classifier	AUC 0.637 (modest) but well calibrated
Benchmark forecast	Last value is best: MAE 4.31 USD/t
Data validation	48 of 48 checks passed
<div align="center">
<img src="docs/images/forecast-backtest.png" alt="Forecast backtest" width="620"/>
</div>
> These numbers come from the project's saved reports (`Backend/artifacts/model_card.json`, `ds_report.json`) and are based on **simulated data**.
---
📁 Project Structure
```text
FreightX-AI/
├── README.md
├── requirements.txt · .env.example · run_project.sh · run_project.bat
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
│   └── tests/                 # test_acceptance.py
├── Database/                  # schema.sql, init_db.py
├── Frontend/                  # index, auth, dashboard, owner (.html)
│   └── assets/                # css/, js/, img/
├── EDA/                       # run_freight_eda.py, output_reports/
├── Datasets for FreightX/     # simulated datasets + manifest
└── Dataset UN Comtrade/, DATASET2 ... DATASET6   # original collected files
```
---
🚀 How to Run
Requirements: Python 3.11+ (3.12 recommended) and a running MySQL server.
1. Create a virtual environment and install packages
```bash
python -m venv venv
# Windows:
.\venv\Scripts\Activate.ps1
# Linux / Mac:
source venv/bin/activate

pip install -r requirements.txt
```
2. Configure settings. Copy `.env.example` to `.env` and edit it:
```env
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=freightx_ai_v2
JWT_SECRET=put-a-long-random-string-here
OWNER_EMAIL=owner@freightx.ai
OWNER_PASSWORD=Owner@12345
GROQ_API_KEY=            # optional, enables the Xkai LLM answers
```
3. Start the application
```bash
python -m Database.init_db
python -m uvicorn Backend.main:app --host 127.0.0.1 --port 8010
# or: bash run_project.sh   (Windows: run_project.bat)
```
Open http://127.0.0.1:8010. Register to use the user dashboard, or sign in with the owner credentials for the owner console. Health check: `/health`.
Optional commands
```bash
python EDA/run_freight_eda.py                          # regenerate EDA reports
python -m Backend.ml.generate_datasets                 # regenerate simulated data
python -m Backend.ml.train_model --allow-synthetic     # retrain models
python -m Backend.tests.test_acceptance                # run tests (server must be running)
```
> 🔒 Change the default owner password and JWT secret before any shared deployment.
> 📌 `scikit-learn==1.8.0` is pinned because the shipped model file was trained with it.
---
✨ Features Overview
<img src="docs/images/xkai-logo.png" align="right" width="90" alt="Xkai assistant"/>
User dashboard (12 tabs): Overview · Freight Cost Predictor · Voyage Simulation · Analytics · Prediction History · Agent and Learning · Xkai Assistant · Data Science Lab · Live Maritime News · Model Insights · Profile and Settings · Help
Owner console: user management, dataset information, data science lab, model monitoring, RL statistics and policy updates, logs and configuration
💰 Predict cost, transit time and delay risk with an 80% range
🏷️ Compare all options with badges: Lowest cost, Fastest, Lowest risk, Quickest to fix
🔍 Understand each estimate with the Shapley factor table
📄 Download PDF and CSV reports with a data-lineage footer
💬 Ask Xkai and read live maritime news
🧠 Give feedback so the recommendation policy can improve under owner control
Strengths and limitations
✅ Strengths	⚠️ Limitations
Leakage-safe, time-based evaluation	Models trained on simulated shipment data
Calibrated intervals, exact explanations	Data ends December 2024 and is carried forward
Honest baselines	Bulk cargo only; no container or multimodal
Constraint-aware recommendations	Port draft limits are simplified assumptions
Secure, auditable multi-user system	Delay classifier is modest (AUC 0.64)
---
🔭 Future Scope
Real data: obtain real fixture and charter records, retrain, and re-measure every metric
Live feeds: real-time BDI, bunker prices, FX and port congestion
Advanced time series: ARIMA, Prophet, LSTM or temporal transformers
Richer optimisation: charter timing, multi-port planning, demurrage and insurance
Port intelligence: AIS waiting times and weather data for cyclone and monsoon risk
Model operations: drift monitoring, scheduled retraining, model registry
Scenario simulation: Suez or Red Sea closure, sudden BDI spikes
Deployment: Docker, HTTPS, rate limiting, managed cloud database
Wider scope: more commodities and West Coast ports
🏁 Conclusion
FreightX AI turns scattered market and operational data into a practical decision tool for overseas bulk-cargo procurement. The team built the full chain: data preparation, validation, EDA, leakage-safe features, seven prediction models with calibrated intervals, exact explanations, a constraint-aware recommender, a safe reinforcement learning loop, a retrieval-based assistant and a secure web application with reporting. With real freight records and live feeds, the same pipeline can be retrained without redesign.
---
👥 Team
<div align="center">
🚢 CargoCoders
#	Member
1	Pratiksha Dharne
2	Sakshi Waghule
3	Komal Ghadge
Virtual Python Data Science Batch
<sub>Made with ❤️ by Team CargoCoders · Thank you for visiting!</sub>
</div>

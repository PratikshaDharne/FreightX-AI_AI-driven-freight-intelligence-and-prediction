# FreightX AI
### AI-Driven Freight Intelligence, Financial Forecasting & Vessel Chartering

<p align="center">
  <strong>Transforming maritime freight data into smarter financial and procurement decisions.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.13-blue?logo=python" />
  <img src="https://img.shields.io/badge/Machine%20Learning-AI-orange" />
  <img src="https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi" />
  <img src="https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?logo=streamlit" />
  <img src="https://img.shields.io/badge/MySQL-Database-4479A1?logo=mysql" />
  <img src="https://img.shields.io/badge/Status-Development-yellow" />
</p>

---

## Overview

**FreightX AI** is a data-driven freight intelligence and financial forecasting platform designed to support maritime logistics, international bulk cargo procurement, and vessel chartering decisions.

The project explores how historical freight market trends, commodity price movements, foreign exchange fluctuations, and port-level activity can be combined to generate meaningful insights for international shipping operations.

The system focuses on overseas bulk commodity imports into India's East Coast ports, helping analyze freight cost movements and support more informed procurement and vessel chartering decisions.

Rather than treating freight prediction as an isolated machine learning problem, FreightX connects predictive analytics with the financial and operational factors that influence maritime transportation costs.

## The Problem

International maritime freight operations involve several interconnected uncertainties:

- **Freight Rate Volatility:** Shipping costs fluctuate with global demand, vessel availability, and market conditions.
- **Commodity Price Fluctuations:** Coal and other bulk commodity prices influence procurement expenditure.
- **Currency Risk:** USD-INR exchange rate movements affect the landed cost of overseas imports.
- **Market Dependencies:** Freight rates are influenced by broader shipping market indicators such as the Baltic Dry Index.
- **Procurement Decisions:** Selecting suitable procurement and vessel chartering windows requires analyzing multiple financial and operational variables.

FreightX aims to bring these data points together into a unified analytical workflow.

## Key Features

| Feature | Description |
|---|---|
| Freight Rate Forecasting | Predictive analysis of historical freight rate patterns |
| Financial Intelligence | Analysis of commodity prices and currency fluctuations |
| Market Trend Analysis | Study of shipping market indicators, including BDI |
| Vessel Chartering Support | Analytical insights to support chartering decisions |
| Port Intelligence | Analysis of Indian port traffic and activity |
| Interactive Dashboard | Visual exploration of freight and financial indicators |
| API Integration | Backend endpoints for accessing analytical services |

## System Architecture

```mermaid
flowchart TD
    A["Historical & Market Data"] --> B["Data Ingestion"]
    B --> C["Data Cleaning & Validation"]
    C --> D["Exploratory Data Analysis"]
    D --> E["Feature Engineering"]
    E --> F["Machine Learning Models"]
    F --> G["Freight Rate Forecasting"]
    G --> H["Financial & Market Insights"]
    H --> I["Vessel Chartering Decision Support"]
    I --> J["Streamlit Dashboard"]

    K["MySQL Database"] <--> B
    K <--> H
    L["FastAPI Backend"] <--> F
    L <--> J
```

## Data Sources & Analytical Variables

The project uses historical datasets covering the 2018–2024 period.

| Dataset | Important Variables | Purpose |
|---|---|---|
| Coal Import Data | Import quantities, commodity and trade information | Analyze bulk import patterns |
| Commodity Prices | Historical commodity price movements | Understand procurement cost trends |
| Baltic Dry Index | Freight market index values | Capture shipping market movements |
| USD-INR Exchange Rates | Historical currency rates | Analyze currency-related cost exposure |
| Indian Port Traffic | Port-wise traffic and activity | Study maritime import patterns |

*Dataset coverage and availability depend on the individual source files.*

## Machine Learning Workflow

The analytical pipeline follows a structured data science workflow:

**1. Data Collection**
- Collect historical freight, commodity, currency and port datasets.
- Organize data for further analysis.

**2. Data Preprocessing**
- Handle missing values and inconsistent records.
- Convert date fields into usable formats.
- Standardize and validate relevant features.

**3. Exploratory Data Analysis**
- Analyze historical trends and distributions.
- Study relationships between freight rates, market indices and financial indicators.
- Identify patterns and potential anomalies.

**4. Feature Engineering**
- Prepare relevant numerical and temporal features.
- Combine market and financial indicators where appropriate.
- Create model-ready datasets.

**5. Model Development**
- Develop machine learning models for freight rate prediction.
- Evaluate model performance using appropriate validation metrics.
- Compare predictions against historical observations.

**6. Decision Support**
- Present forecasting outputs and market insights.
- Support financial analysis and vessel chartering decisions.

## Technology Stack

| Category | Technologies |
|---|---|
| Programming | Python |
| Data Analysis | Pandas, NumPy |
| Visualization | Matplotlib, Seaborn, Plotly |
| Machine Learning | Scikit-learn |
| Backend | FastAPI, REST APIs |
| Frontend | Streamlit |
| Database | MySQL |
| Development | Git, GitHub, VS Code |

## Project Structure

The following is a suggested logical organization; adjust it to match the actual repository.

```text
FreightX-AI/
│
├── data/
│   ├── raw/
│   └── processed/
│
├── notebooks/
│   ├── data_exploration.ipynb
│   ├── feature_engineering.ipynb
│   └── model_development.ipynb
│
├── src/
│   ├── data_processing/
│   ├── features/
│   ├── models/
│   └── forecasting/
│
├── api/
│   └── main.py
│
├── dashboard/
│   └── app.py
│
├── models/
│
├── reports/
│
├── requirements.txt
├── .gitignore
└── README.md
```

## Installation & Setup

### 1. Clone the repository

```bash
git clone https://github.com/PratikshaDharne/FreightX-AI_AI-driven-freight-intelligence-and-prediction.git

cd FreightX-AI_AI-driven-freight-intelligence-and-prediction
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure the database

Configure your MySQL connection using environment variables. Keep credentials in a local `.env` file and never commit secrets.

### 5. Run the application

Start the FastAPI backend and Streamlit dashboard using the actual entry-point files in the repository.

Example:

```bash
uvicorn main:app --reload
```

```bash
streamlit run app.py
```

*The example entry points may need adjustment to match the repository's actual file locations.*

## Expected Analytical Outcomes

FreightX is designed to provide:

- Historical freight market trend analysis.
- Machine learning-based freight rate forecasts.
- Insights into commodity and currency movements.
- Port activity analysis.
- Data-driven support for maritime procurement and chartering decisions.

Model performance and financial benefits should be reported only after validation on the actual project datasets.

## Future Scope

- Integration of real-time freight market indicators.
- Advanced time-series forecasting models.
- Vessel availability and charter cost optimization.
- Port congestion and turnaround-time analysis.
- Scenario-based financial simulations.
- Model monitoring and automated retraining.
- Cloud deployment and scalable data pipelines.

## Project Motivation

FreightX explores the intersection of **Data Science, Financial Analytics, Machine Learning and Maritime Logistics**.

The goal is to demonstrate how multiple sources of economic and operational data can be transformed into actionable analytical insights for complex real-world industries.

---

## Author

**Pratiksha Dharne**

B.Tech – Artificial Intelligence & Data Science  
Vishwakarma Institute of Technology, Pune

- GitHub: [@PratikshaDharne](https://github.com/PratikshaDharne)
- LinkedIn: [Connect with me](https://www.linkedin.com/)

---

<p align="center">
  <strong>FreightX AI — From Freight Data to Financial Intelligence.</strong>
</p>

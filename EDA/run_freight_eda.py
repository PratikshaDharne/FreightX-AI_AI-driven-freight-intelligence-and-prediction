"""Exploratory data analysis over the six dataset sources. Writes cleaned masters, missing-value logs,
descriptive statistics and a correlation heatmap to EDA/output_reports/.
Run from the project root:  python EDA/run_freight_eda.py"""
import os, sys
import pandas as pd, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from Backend.ml.generate_datasets import PATHS

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output_reports")
os.makedirs(OUT, exist_ok=True)
SOURCES = {"d1_comtrade": PATHS["d1"], "d2_worldbank": PATHS["d2"], "d3_baltic_dry_monthly": PATHS["d3"], "d4_usd_inr": PATHS["d4"], "d5_ports": PATHS["d5"], "d6_master": PATHS["d6"]}

for name, path in SOURCES.items():
    df = pd.read_csv(path)
    df.drop_duplicates().to_csv(os.path.join(OUT, name + "_cleaned_master.csv"), index=False)
    df.isna().sum().rename("missing").to_frame().assign(pct=lambda d: (d.missing / len(df) * 100).round(2)).to_csv(os.path.join(OUT, name + "_missing_values.csv"))
    df.describe(include="all").T.to_csv(os.path.join(OUT, name + "_desc_stats.csv"))
    print("%-24s rows=%6d cols=%2d missing=%d duplicates=%d" % (name, len(df), df.shape[1], int(df.isna().sum().sum()), int(df.duplicated().sum())))

master = pd.read_csv(PATHS["d6"]); master.to_csv(os.path.join(OUT, "master_freight_forecasting_ready_2018_2024.csv"), index=False)
num = master.select_dtypes("number"); corr = num.corr()
corr.round(3).to_csv(os.path.join(OUT, "master_correlation_matrix.csv"))
fig, ax = plt.subplots(figsize=(11, 9)); im = ax.imshow(corr, cmap="PuBu", vmin=-1, vmax=1)
ax.set_xticks(range(len(corr))); ax.set_xticklabels(corr.columns, rotation=75, ha="right", fontsize=8); ax.set_yticks(range(len(corr))); ax.set_yticklabels(corr.columns, fontsize=8)
fig.colorbar(im, shrink=0.8); ax.set_title("Correlation heatmap: integrated monthly dataset (2018-2024)"); fig.tight_layout(); fig.savefig(os.path.join(OUT, "master_correlation_heatmap.png"), dpi=130)
print("reports written to", OUT)

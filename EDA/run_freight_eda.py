import os
import glob
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as seaborn_plt

# Configure plotting style
seaborn_plt.set_theme(style="whitegrid")

# Define paths based on your repository structure
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# Adjust path depending on where you save this script relative to 'Datasets for FreighX'
DATA_DIR = os.path.join(BASE_DIR, "..", "Datasets for FreighX")
if not os.path.exists(DATA_DIR):
    # Fallback if running from root
    DATA_DIR = os.path.join(BASE_DIR, "FreightX-AI_AI-driven-freight-intelligence-and-prediction-main", "Datasets for FreighX")

OUTPUT_DIR = os.path.join(BASE_DIR, "output_reports")
os.makedirs(OUTPUT_DIR, exist_ok=True)

def load_and_concat(folder_name, file_extension="*.csv"):
    """Helper function to load and concatenate split files in a given directory."""
    folder_path = os.path.join(DATA_DIR, folder_name)
    search_path = os.path.join(folder_path, file_extension)
    files = glob.glob(search_path)
    
    if not files:
        print(f"Warning: No files found in {folder_path} matching {file_extension}")
        return pd.DataFrame()
    
    dfs = []
    for f in files:
        try:
            if f.endswith('.xlsx') or f.endswith('.xls'):
                df = pd.read_excel(f)
            else:
                df = pd.read_csv(f, low_memory=False)
            dfs.append(df)
        except Exception as e:
            print(f"Error reading {f}: {e}")
            
    if dfs:
        combined_df = pd.concat(dfs, ignore_index=True).drop_duplicates()
        return combined_df
    return pd.DataFrame()

def run_eda_pipeline():
    print("=" * 60)
    print("STARTING FREIGHT-X EDA & DATA CONSOLIDATION PIPELINE (2018-2024)")
    print("=" * 60)

    # --- Step 1: Load the 6 Dataset Categories ---
    print("\n[1/6] Loading raw datasets...")
    df_comtrade = load_and_concat("Dataset UN Comtrade")
    df_worldbank = load_and_concat("DATASET2_worldbank prices")
    df_bdi = load_and_concat("DATASET3_baltic_dry_index")
    df_exinus = load_and_concat("DATASET4_usd_inr_monthly_2018_2024")
    
    # Port traffic contains both CSV and Excel files
    df_ports_csv = load_and_concat("DATASET5_india_major_ports_coal_traffic_2018_2024", "*.csv")
    df_ports_xlsx = load_and_concat("DATASET5_india_major_ports_coal_traffic_2018_2024", "*.xlsx")
    df_ports = pd.concat([df_ports_csv, df_ports_xlsx], ignore_index=True).drop_duplicates()

    df_forecasting = load_and_concat("DATASET6_final_freight_forecasting2018_2024")

    datasets = {
        "UN_Comtrade": df_comtrade,
        "WorldBank_Prices": df_worldbank,
        "Baltic_Dry_Index": df_bdi,
        "USD_INR": df_exinus,
        "India_Ports_Traffic": df_ports,
        "Freight_Forecasting": df_forecasting
    }

    # --- Step 2: Generate Univariate EDA & Missing Value Reports ---
    print("\n[2/6] Generating missing values and summary statistics reports...")
    eda_summary_log = []

    for name, df in datasets.items():
        print(f" -> Analyzing {name}: Shape {df.shape}")
        
        # Missing values report
        missing_vals = df.isnull().sum()
        missing_pct = (df.isnull().mean() * 100).round(2)
        missing_report = pd.DataFrame({'Missing_Count': missing_vals, 'Missing_Percentage': missing_pct})
        missing_report = missing_report[missing_report['Missing_Count'] > 0]
        
        # Save individual dataset reports
        df.to_csv(os.path.join(OUTPUT_DIR, f"{name}_cleaned_master.csv"), index=False)
        if not missing_report.empty:
            missing_report.to_csv(os.path.join(OUTPUT_DIR, f"{name}_missing_values.csv"))
            
        # Descriptive statistics
        desc_stats = df.describe(include='all').T
        desc_stats.to_csv(os.path.join(OUTPUT_DIR, f"{name}_desc_stats.csv"))
        
        eda_summary_log.append({
            "Dataset": name,
            "Total_Rows": df.shape[0],
            "Total_Columns": df.shape[1],
            "Missing_Columns_Count": len(missing_report)
        })

    # Save overall summary log
    summary_df = pd.DataFrame(eda_summary_log)
    summary_df.to_csv(os.path.join(OUTPUT_DIR, "overall_datasets_summary.csv"), index=False)
    print("\nSaved all individual cleaned master files and summary statistics to 'output_reports/'.")

    # --- Step 3: Time-Series Alignment & Master Merge Preparation ---
    print("\n[3/6] Performing Bivariate & Timeline Analysis...")
    
    # Standardizing and parsing dates for key economic/forecasting components where applicable
    # Example parsing for Baltic Dry Index if 'Date' column exists
    if not df_bdi.empty and 'Date' in df_bdi.columns:
        df_bdi['Parsed_Date'] = pd.to_datetime(df_bdi['Date'], errors='coerce')
        df_bdi['YearMonth'] = df_bdi['Parsed_Date'].dt.to_period('M')
        
    if not df_exinus.empty:
        # Identify date/month columns dynamically
        date_col = [c for c in df_exinus.columns if 'date' in c.lower() or 'month' in c.lower() or 'time' in c.lower()]
        if date_col:
            df_exinus['Parsed_Date'] = pd.to_datetime(df_exinus[date_col[0]], errors='coerce')
            df_exinus['YearMonth'] = df_exinus['Parsed_Date'].dt.to_period('M')

    # --- Step 4: Correlation Matrix & Feature Heatmap ---
    print("\n[4/6] Computing correlation matrices on numerical features...")
    for name, df in datasets.items():
        num_df = df.select_dtypes(include=[np.number])
        if not num_df.empty and num_df.shape[1] > 1:
            corr_matrix = num_df.corr()
            corr_matrix.to_csv(os.path.join(OUTPUT_DIR, f"{name}_correlation_matrix.csv"))
            
            # Generate and save correlation heatmap plot
            plt.figure(figsize=(8, 6))
            seaborn_plt.heatmap(corr_matrix, annot=False, cmap='coolwarm', cbar=True)
            plt.title(f"Correlation Heatmap - {name}")
            plt.tight_layout()
            plt.savefig(os.path.join(OUTPUT_DIR, f"{name}_correlation_heatmap.png"))
            plt.close()

    # --- Step 5: Master Forecasting Dataset Assembly ---
    print("\n[5/6] Building unified final master dataset for machine learning models...")
    # Using dataset 6 (forecasting) or merging primary indicators as the base modeling frame
    if not df_forecasting.empty:
        master_model_ready = df_forecasting.copy()
        # Clean column names
        master_model_ready.columns = [str(c).strip().lower().replace(" ", "_") for c in master_model_ready.columns]
        
        # Save final modeling dataset
        final_master_path = os.path.join(OUTPUT_DIR, "master_freight_forecasting_ready_2018_2024.csv")
        master_model_ready.to_csv(final_master_path, index=False)
        print(f"Successfully generated final master modeling dataset: {final_master_path}")
    else:
        print("Notice: Forecasting base dataset was empty. Please verify source files.")

    print("\n[6/6] EDA Pipeline completed successfully!")
    print("=" * 60)
    print(f"All outputs, CSV reports, and visualizations are saved under: {OUTPUT_DIR}")
    print("=" * 60)

if __name__ == "__main__":
    run_eda_pipeline()
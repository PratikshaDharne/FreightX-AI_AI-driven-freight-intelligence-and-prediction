# Datasets for FreightX (v2)

## IMPORTANT: the CSV files here are SYNTHETIC
They were produced by `python -m Backend.ml.generate_datasets` (seeded simulator) so the system can run end to end. `DATA_MANIFEST.json` marks every file `"provenance": "synthetic"`.
**Training refuses simulated data** unless you pass `--allow-synthetic`, and every screen and report then says the models are trained on simulated data.
No real freight-rate records could be collected while this build was made (no internet access, and per-shipment freight rates are commercial data). Nothing here is, or should be described as, verified real-world data.

## Moving to real data (what to supply)
Replace each file with real observations using the same column names, set `"provenance": "real"` for it in `DATA_MANIFEST.json`, then run
`python -m Backend.ml.train_model` (validation runs first and stops on any error).

| Need | Suggested real sources (check licences) | File / key columns |
|---|---|---|
| Freight rates USD/t per shipment or fixture (the target) | Your own charter-party / fixture records; Baltic Exchange route assessments (e.g. Capesize C-routes, Panamax P-routes, Supramax S-routes); Platts / Argus / Clarksons fixtures | `shipments_training_*.csv`: month, origin, port, cargo_type, vessel_type, transport_mode, tonnage, distance_nm, freight_rate_usd_t |
| Time-charter hire USD/day | Baltic Exchange time-charter averages, Clarksons | tc_hire_usd_day, tc_cost_usd_t |
| COA rates | Your contracts | coa_rate_usd_t, annual_volume_ratio |
| Transit time and delay targets (actual) | AIS-derived voyage data (MarineTraffic, Spire, Kpler) or your voyage reports | transit_days, delayed (define: arrival 2+ days after plan) |
| Vessel availability / fixture lead time | Broker reports, your chartering desk logs | fixture_days |
| Baltic Dry Index | Baltic Exchange (licensed) | `DATASET3_*`: month, bdi_avg, bdi_vol_pct |
| USD/INR | RBI / FBIL reference rates (public) | `DATASET4_*`: month, usd_inr_avg, usd_inr_mom_pct |
| Commodity benchmarks | World Bank Commodity Price Data ("Pink Sheet", public) | `DATASET2_*`: month, coal_australia_usd_t, coking_coal_usd_t, iron_ore_usd_t, energy_index |
| Port traffic and congestion | Ministry of Ports, Shipping and Waterways / Indian Ports Association monthly statistics; port authority reports; AIS waiting times | `DATASET5_*`: month, port, total_coal_mt, capacity_mt, utilisation_pct, avg_waiting_days |
| Trade flows | UN Comtrade (public API key) | `Dataset UN Comtrade`: period, partner, cargo_group, qty_kt, unit_value_usd_t |

Rules the pipeline enforces: a chronological split (train 2018-2022, validation 2023, test 2024, adjust in `train_model.py` for your date range), market features lagged to what was published before the shipment month (see `Backend/ml/features.py`), no look-ahead (checked), bulk-carrier shipments only, validation of schema, ranges, duplicates, month gaps, target validity and vessel/port consistency.

## Files in this folder (all synthetic)
| Dataset | Folder | File |
|---|---|---|
| 1 UN Comtrade | `Dataset UN Comtrade` | `comtrade_india_coal_imports_monthly_2018_2024.csv` |
| 2 World Bank | `DATASET2_worldbank prices` | `worldbank_commodity_prices_monthly_2018_2024.csv` |
| 3 Baltic Dry Index | `DATASET3_baltic_dry_index` | `bdi_monthly_2018_2024.csv`, `bdi_daily_2018_2024.csv` |
| 4 USD/INR | `DATASET4_usd_inr_monthly_2018_2024` | `usd_inr_monthly_2018_2024.csv` |
| 5 Major ports (East Coast + extras) | `DATASET5_india_major_ports_coal_traffic_2018_2024` | `india_major_ports_coal_traffic_monthly_2018_2024.csv` |
| 6 Final base + training table | `DATASET6_final_freight_forecasting2018_2024` | `master_freight_forecasting_ready_2018_2024.csv`, `shipments_training_synthetic.csv` |

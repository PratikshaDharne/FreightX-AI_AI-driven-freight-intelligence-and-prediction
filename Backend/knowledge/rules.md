# FreightX AI v2 documented rules and project facts

## Purpose and scope
FreightX AI v2 is an intelligent freight forecasting and chartering decision system for bulk cargo (mainly coal) bought overseas and delivered to the EAST COAST of India. It predicts the cost of moving the cargo under different charter types, compares four vessel types, and recommends the best vessel and charter type together. Xkai explains these results using only project data.

## Data sources used by the models
Dataset 1 is UN Comtrade bilateral trade flow: monthly coal import quantity (kilotonnes) and unit value (USD per tonne) from each origin country into India.
Dataset 2 is the World Bank commodity price benchmark: thermal coal, coking coal and iron ore prices in USD per tonne, plus an energy index that drives fuel cost. The benchmark depends on the cargo type.
Dataset 3 is the Baltic Dry Index: monthly average level, volatility (percent) and month-on-month momentum. A high index means a tight, expensive shipping market.
Dataset 4 is the USD/INR monthly average exchange rate and its monthly change. It affects port charges paid in rupees.
Dataset 5 is Indian major ports coal traffic: monthly throughput in million tonnes, capacity, utilisation percent and average waiting days (a congestion measure). The east coast ports are Paradip, Visakhapatnam, Krishnapatnam, Gangavaram, Haldia and Chennai/Ennore.
Dataset 6 is the integrated monthly forecasting base that joins all sources and the average freight rates.
The baseline period is January 2018 to December 2024. A later shipment month uses the December 2024 market data and the result shows a warning.

## Vessel types, port limits and feasibility
Handysize carries up to 35,000 tonnes, Supramax up to 60,000, Panamax up to 80,000 and Capesize up to 170,000 tonnes. A vessel is feasible only if the cargo fits and the port can take that vessel size. Simplified draft limits used here: Paradip, Visakhapatnam, Krishnapatnam and Gangavaram can take a Capesize; Chennai/Ennore up to a Panamax; Haldia (river port) up to a Supramax. These limits are modelling assumptions and should be confirmed with the port. Utilisation is cargo weight divided by vessel capacity; low utilisation raises the cost per tonne.

## Charter types
Voyage charter: the price is per tonne of cargo. The shipowner pays fuel (bunkers) and port fees and controls operations, and carries the cost of delays. Best for a single known shipment.
Time charter: the price is a daily hire. The charterer (you) pays fuel, port fees and every day of hire including delay and waiting days, and controls operations. It can be cheaper when the market is soft, the route is short and delays are unlikely, but it exposes you to delay costs.
COA (contract of affreightment): a per-tonne rate for a total cargo volume carried over several voyages. The owner pays fuel and port fees. It needs at least 3 liftings a year (annual volume at least 3 times this shipment) and gives a volume discount that is smaller in a tight market.
Bareboat charter: the charterer leases the empty ship and runs it with its own crew and management, paying fuel and port fees. It is not a cargo-procurement option and is never recommended.

## What the models predict
Each of these is predicted by its own trained model: voyage charter rate (USD per tonne), time charter all-in cost to you (USD per tonne, including hire, fuel, port fees and delay days), time charter daily hire (USD per day), COA rate (USD per tonne), transit time (days), vessel availability (days needed to fix a suitable vessel, longer means scarcer) and delay risk (probability of a delay of two days or more). The likely range is an 80 percent interval from quantile models.

## Seasons on the east coast
October to December is the Bay of Bengal cyclone season: ports can close, delay risk and fixture time rise. June to September is the south-west monsoon: rough seas add some delay risk. January to May is fair weather with the lowest delay risk. Month effects enter every model.

## Transport mode
Only dry-bulk cargo moved by bulk carrier (Handysize, Supramax, Panamax, Capesize) is modelled. Container and multimodal freight are not supported because there is no data for them; selecting them returns a clear error instead of a prediction.

## Data timing and staleness
Each prediction is made as of a forecast cutoff, the first day of the shipment month. Market indicators use only data published before the cutoff: Baltic Dry Index, USD/INR, World Bank prices and port traffic lag one month, UN Comtrade lags two months. If the datasets end before that (they end in December 2024), the latest observation is carried forward and the result is labelled as an estimate from older data. The system has no live market feed and never claims one.

## Recommendation rule
The system evaluates every vessel class (4) and charter type (3). If the cargo exceeds what one vessel or port can take, a multi-lifting alternative (up to 4 liftings, cost per tonne predicted at the smaller lifting size, delay chance of any lifting) is calculated and compared. For each option it has the freight rate in USD per tonne with an 80 percent interval, total freight cost (unrounded rate times quantity), transit time, delay probability, vessel availability and utilisation of usable capacity. Buyer delay risk is the delay chance for a time charter and half of it for a voyage charter or COA, because the shipowner carries the delay cost.
Optional constraints (maximum budget, required arrival date, maximum delay risk) flag options that break them; ranking uses only options that meet all constraints, or says plainly that none do.
Profiles: Lowest cost ranks by cost only. Lowest risk picks the lowest buyer delay risk among options whose cost is within 25 percent of the cheapest feasible option. Balanced uses a weighted sum of min-max normalised cost, transit time and delay risk with explicit weights (default cost 0.5, time 0.2, risk 0.3, configurable). Badges Lowest cost, Fastest, Lowest risk and Quickest to fix are only given to the option that is best on that single measure.
Procurement price, if given, adds a partial landed view (procurement plus freight) in USD; insurance, duties, port handling and demurrage are excluded and listed as such.

## What moved this estimate
Exact Shapley values over eight factor groups (nine for COA with contract volume): Global Price Benchmark (Dataset 2), Baltic Dry Index Market Volatility (Dataset 3), Currency Fluctuation USD/INR (Dataset 4), Port Congestion and Traffic Volume (Dataset 5), Bilateral Trade Flow (Dataset 1), Route Distance, Cargo Vessel and Mode, and Shipment Size and Season. Impacts are in USD per tonne against an average shipment and add up exactly to the predicted rate. A positive impact raises the cost.

## Reinforcement learning and feedback
A contextual bandit (LinUCB with epsilon-greedy exploration) chooses among the three ranking profiles when the user selects Auto. Profiles chosen explicitly by the user are not used for learning. After a shipment the user can say whether they used the recommendation (and which vessel and charter type they actually used). If used, the user gives satisfaction from 1 to 5 and may give the actual cost per tonne, actual transit days and whether it was delayed. If not used, the answer is stored but no reward is created.
Reward: 2 times the weighted average of satisfaction score (0.5), cost score (0.25) and time score (0.25) minus 1, then minus 0.15 if delayed, limited to minus 1 to plus 1. Cost and time scores are 1 when the actual value is at or below the prediction and fall by 2.5 points per 100 percent overrun.
The policy changes only when the owner runs a validated learning update: at least 30 new reward records, a candidate trained on the oldest 75 percent, estimated on the newest 25 percent by self-normalised inverse propensity scoring, accepted only if better than the current policy by at least 0.01 with at least 3 matched hold-out samples. Until then the active policy is version 0, the initial prior, and recommendations have not learned from feedback.

## Forecasting
A monthly freight-rate forecaster built on Dataset 6 predicts 1 to 6 months ahead and is compared with naive baselines on a rolling backtest. The Data Science page shows which method won; if a naive baseline wins, that is stated plainly.

## Reports
PDF and CSV reports include the inputs, the vessel and charter comparison, the factor breakdown and a data lineage footer.

## Limits
Predictions are model estimates, not market quotes. The included training data is synthetic unless real datasets were loaded and the models retrained; the model information page states the provenance. Xkai only answers from project data and does not use the internet.

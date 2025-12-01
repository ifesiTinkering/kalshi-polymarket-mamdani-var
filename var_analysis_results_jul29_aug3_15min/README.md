# VAR Price Discovery Analysis: Polymarket vs Kalshi
## Mamdani NYC Mayor Market (July 29 - August 3, 2025) - 15 Minute Intervals

### Key Finding
**NO SIGNIFICANT lead-lag relationship detected at 15-minute intervals**

Neither platform significantly predicts the other at this frequency.

---

### Summary Statistics

| Metric | Value |
|--------|-------|
| Time Period | July 29 - Aug 3, 2025 |
| Interval | 15 minutes |
| Observations | 245 |
| Optimal Lag (BIC) | 1 |

### VAR Results

**Kalshi Return Equation** (What predicts Kalshi?):
| Variable | Coefficient | p-value | Significance |
|----------|-------------|---------|--------------|
| L1.R_Poly | 0.0697 | 0.6523 | ns |
| L1.R_Kalshi | -0.4195 | 0.0000 | *** |

**Polymarket Return Equation** (What predicts Polymarket?):
| Variable | Coefficient | p-value | Significance |
|----------|-------------|---------|--------------|
| L1.R_Poly | -0.2698 | 0.0000 | *** |
| L1.R_Kalshi | 0.0144 | 0.5359 | ns |

### Granger Causality Tests

| Direction | F-stat | p-value | Result |
|-----------|--------|---------|--------|
| Polymarket → Kalshi | 0.20 | 0.653 | Not significant |
| Kalshi → Polymarket | 0.38 | 0.537 | Not significant |

### Interpretation

1. **No clear price leader at 15-min frequency**: Neither platform significantly predicts the other
2. **Both series show mean reversion**: Negative own-lag coefficients indicate prices correct after moves
3. **Price discovery happens faster than 15 minutes**: Information may be incorporated within a single 15-min window

### Comparison to 30-minute Results

| Metric | 30-min | 15-min |
|--------|--------|--------|
| Observations | 181 | 245 |
| Poly → Kalshi coef | 0.61*** | 0.07 (ns) |
| Kalshi → Poly coef | -0.03 (ns) | 0.01 (ns) |
| Finding | Polymarket leads | No lead-lag |

**Why the difference?** At 30-minute intervals, there's enough time for Kalshi to react to Polymarket moves. At 15-minute intervals, both platforms appear to move together or the lead-lag is too fast to detect.

### Model Diagnostics

- Both return series are stationary (ADF p < 0.001)
- Durbin-Watson ~2.0 (no residual autocorrelation)

---

### Files in this folder

| File | Description |
|------|-------------|
| `var_price_table_jul29_aug3_15min.csv` | Input data with 15-min interval prices and returns |
| `var_price_discovery.py` | VAR analysis script |
| `create_var_price_table.py` | Script to generate the price table |
| `irf_cross_market.png` | Cross-market impulse response functions |
| `irf_all.png` | Full 2x2 IRF matrix |

### How to Reproduce

```bash
# 1. Generate price table (if needed)
python3 create_var_price_table.py

# 2. Run VAR analysis
python3 var_price_discovery.py
```

---

### Reference
Methodology based on: "Price Discovery and Trading in Prediction Markets" (Ng, Peng, Tao, Zhou - November 2025)

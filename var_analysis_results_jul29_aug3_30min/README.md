# VAR Price Discovery Analysis: Polymarket vs Kalshi
## Mamdani NYC Mayor Market (July 29 - August 3, 2025)

### Key Finding
**POLYMARKET LEADS KALSHI in price discovery**

A 1% return on Polymarket predicts a 0.61% return on Kalshi in the next 30-minute period.

---

### Summary Statistics

| Metric | Value |
|--------|-------|
| Time Period | July 29 - Aug 3, 2025 |
| Interval | 30 minutes |
| Observations | 181 |
| Optimal Lag (BIC) | 1 |

### VAR Results

**Kalshi Return Equation** (What predicts Kalshi?):
| Variable | Coefficient | p-value | Significance |
|----------|-------------|---------|--------------|
| L1.R_Poly | 0.6063 | 0.0008 | *** |
| L1.R_Kalshi | -0.4338 | 0.0000 | *** |

**Polymarket Return Equation** (What predicts Polymarket?):
| Variable | Coefficient | p-value | Significance |
|----------|-------------|---------|--------------|
| L1.R_Poly | -0.3354 | 0.0000 | *** |
| L1.R_Kalshi | -0.0334 | 0.1922 | ns |

### Granger Causality Tests

| Direction | F-stat | p-value | Result |
|-----------|--------|---------|--------|
| Polymarket → Kalshi | 11.21 | 0.001 | **Significant** |
| Kalshi → Polymarket | 1.70 | 0.194 | Not significant |

### Interpretation

1. **Polymarket is the price leader**: When new information arrives, it is first reflected in Polymarket prices
2. **Kalshi follows with a lag**: Kalshi prices adjust ~30 minutes after Polymarket
3. **Unidirectional causality**: Polymarket predicts Kalshi, but not vice versa
4. **Effect magnitude**: Stronger than the paper's finding (0.61 vs 0.26), suggesting Polymarket had dominant price discovery for this market

### Model Diagnostics

- Both return series are stationary (ADF p < 0.001)
- Durbin-Watson ~2.0 (no residual autocorrelation)

---

### Files in this folder

| File | Description |
|------|-------------|
| `var_price_table_jul29_aug3.csv` | Input data with 30-min interval prices and returns |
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

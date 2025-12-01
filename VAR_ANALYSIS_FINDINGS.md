# Price Discovery Analysis: Polymarket vs Kalshi
## NYC Mayoral Election (Mamdani Market)

This analysis examines which prediction market—Polymarket or Kalshi—incorporates new information faster for the Zohran Mamdani NYC mayoral race. We follow the VAR methodology from Ng, Peng, Tao & Zhou's paper "Price Discovery and Trading in Prediction Markets" (November 2025).

---

## What We're Measuring

When traders learn something new about an election, where does that information show up first? If Polymarket traders react before Kalshi traders, we'd expect Polymarket price movements to *predict* Kalshi price movements in the following period. That's what "Poly→Kalshi" captures.

A positive, statistically significant Poly→Kalshi coefficient means Polymarket is the "price discovery leader"—it's where informed trading happens first.

---

## The Data

We analyzed ~400k Polymarket trades and ~58k Kalshi trades from April to November 2025, broken into five periods based on major campaign events:

| Period | Dates | Key Events |
|--------|-------|------------|
| Primary Convergence | Jun 23-27 | Democratic primary, Mamdani wins |
| Quiet Period | Jun 28 - Sep 1 | Summer lull, Kalshi goes 24/7 (Aug 7) |
| Walden/Hochul | Sep 2-27 | Walden enters, Hochul endorsement rumors |
| Adams/Debates | Sep 28 - Oct 23 | Adams indictment fallout, debates |
| Final Stretch | Oct 24 - Nov 4 | Final polling, election day |

---

## Results

We ran VAR(1) models at both 15-minute and 30-minute intervals, using only consecutive time periods (gaps in trading are excluded to avoid spurious correlations).

### 15-Minute Intervals

| Period | N | Poly→Kalshi | t-stat | Kalshi→Poly | t-stat |
|--------|--:|------------:|-------:|------------:|-------:|
| Primary Convergence | 248 | 0.019 | 0.94 | 0.042 | 0.22 |
| Quiet Period | 1,825 | -0.120 | -1.88 | 0.023\*\*\* | 2.84 |
| Walden/Hochul | 768 | 0.365\*\*\* | 4.71 | 0.030\* | 1.83 |
| Adams/Debates | 1,597 | 0.073 | 1.08 | -0.003 | -0.38 |
| Final Stretch | 1,112 | 0.066 | 0.97 | -0.003 | -0.26 |

### 30-Minute Intervals

| Period | N | Poly→Kalshi | t-stat | Kalshi→Poly | t-stat |
|--------|--:|------------:|-------:|------------:|-------:|
| Primary Convergence | 115 | -0.018 | -1.05 | -0.384 | -0.81 |
| Quiet Period | 1,455 | -0.011 | -0.16 | 0.005 | 0.55 |
| Walden/Hochul | 737 | -0.018 | -0.25 | -0.004 | -0.23 |
| Adams/Debates | 1,065 | 0.123 | 1.53 | 0.001 | 0.09 |
| Final Stretch | 564 | 0.153\*\* | 2.05 | 0.020 | 0.91 |

\*\*\* p<0.01, \*\* p<0.05, \* p<0.10

### Benchmark (from the paper)
The 2024 presidential election showed Poly→Kalshi = 0.264*** (t=5.60), meaning Polymarket consistently led Kalshi throughout that race.

---

## What This Tells Us

### The Walden/Hochul period is where the action is

At 15-minute intervals, September 2-27 shows strong Polymarket leadership (0.365***, t=4.71). This is actually *stronger* than what the paper found for the presidential election. During this window—when Eric Walden entered the race and Hochul endorsement rumors swirled—Polymarket was clearly processing information faster than Kalshi.

Interestingly, this doesn't show up at 30-minute intervals at all. The effect seems to happen fast and wash out within half an hour.

### The Quiet Period tells a different story

During the summer lull (Jun 28 - Sep 1), we actually see *Kalshi leading Polymarket* at 15-minute intervals (0.023***, t=2.84). This is the opposite of what we'd expect based on the presidential election findings.

One possible explanation: this period includes Kalshi's transition to 24/7 trading on August 7th. Before that, Kalshi was closed from 3-8am ET, which might have created odd dynamics where overnight Polymarket movements "followed" the previous day's Kalshi close.

### The Final Stretch depends on your interval

At 30 minutes, the last two weeks before the election show Polymarket leading (0.153**, t=2.05). At 15 minutes, nothing significant. This suggests slower information incorporation—maybe less active arbitrage in this smaller market compared to the presidential race.

### Most periods show no relationship

For the majority of this market's life, there's no statistically significant lead-lag relationship in either direction. Unlike the presidential election where Polymarket consistently led, the Mamdani market seems more fragmented.

---

## Why This Matters

The original paper made a strong case that Polymarket leads Kalshi in price discovery for major elections. Our findings suggest this isn't universal:

1. **Market size matters.** The Mamdani race had far less volume than a presidential election. With fewer arbitrageurs actively trading both platforms, price discrepancies can persist longer.

2. **The relationship isn't constant.** Even within a single market, price discovery leadership can shift based on what's happening in the race and how actively traders are paying attention.

3. **Interval choice matters.** 15-minute and 30-minute analyses tell different stories. Faster intervals may capture quick arbitrage; slower intervals may capture more fundamental information flow.

---

## Technical Notes

- **Methodology:** VAR(1) model following Ng et al. (2025)
- **Returns:** Log returns, expressed in percentage terms
- **Consecutive intervals only:** We exclude any time gaps to avoid comparing prices across breaks in trading
- **Kalshi 24/7 transition:** Kalshi went 24/7 on August 7, 2025; before that, closed 3-8am ET

---

## Files

- `var_results_15min.txt` — Full 15-minute interval results
- `var_results_30min.txt` — Full 30-minute interval results
- `var_analysis_15min.py` — Script for 15-minute analysis
- `var_analysis_corrected.py` — Script for 30-minute analysis
- `var_price_table_chunk*.csv` — Preprocessed price data by period

---

*Analysis conducted December 2025*

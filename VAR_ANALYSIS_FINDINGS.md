# How Fast Do Prediction Markets React to News?
## A Price Discovery Analysis of the 2025 NYC Mayoral Race

Prediction markets are sometimes called "the best pollsters" — they aggregate information from people willing to put money behind their beliefs. But when news breaks, which platform reacts first? This analysis looks at Polymarket and Kalshi during the Zohran Mamdani NYC mayoral race to understand how quickly these markets process real-world events.

---

## The Setup: Two Platforms, Different Starting Points

Kalshi and Polymarket approached this race differently from the start.

**Kalshi** launched its market asking "Who will be the Democratic nominee?" — a somewhat odd framing for New York City, where winning the Democratic primary essentially means winning the general election. This market had been live since late 2024, tracking the primary race.

**Polymarket** entered later but asked the more direct question: "Who will win the NYC mayoral election?" with candidates like Mamdani, Cuomo, and others.

The two platforms weren't tracking the same event until **June 25, 2025**, when Polymarket's market structure aligned with Kalshi's after the Democratic primary. This is when our analysis begins — before this, we're comparing apples to oranges.

---

## The Timeline: Key Events That Moved Markets

| Date | Event | Why It Matters |
|------|-------|----------------|
| **Jun 24** | Democratic Primary | Mamdani wins, shocking the establishment. Markets scramble to price this in. |
| **Jun 25** | Markets Align | First day both platforms are tracking the same question. |
| **Jun 23-27** | Primary Convergence | Both markets react to primary results; prices converge from very different starting points. |
| **Aug 7** | Kalshi Goes 24/7 | Before this, Kalshi closed 3-8am ET. Now both platforms trade around the clock. |
| **Sep 2** | Eric Walden Enters | New candidate shakes up the race. |
| **Sep 15** | Hochul Endorsement Rumors | Governor's potential backing creates uncertainty. |
| **Sep 25** | Adams Indictment Fallout | Mayor's legal troubles ripple through NYC politics. |
| **Oct 8-15** | Debate Season | Candidates face off; traders react in real-time. |
| **Nov 4** | Election Day | Market resolves. |

---

## The Research Question

When something happens in the NYC mayoral race — a debate gaffe, an endorsement, a scandal — where does the market move first?

If Polymarket traders react before Kalshi traders, we'd expect Polymarket price changes to *predict* Kalshi price changes in the following period. That's what "Poly→Kalshi" measures in a VAR model.

Think of it as asking: **Which platform is faster journalism?**

---

## Breaking Down the Race Into Periods

I segmented the race into five periods based on the events above, then ran VAR analysis on each to see who led price discovery when it mattered:

### Period 1: Primary Convergence (June 23-27)

This is the most chaotic period. Mamdani just won the primary. Polymarket had him around 20-40 cents; Kalshi had him at 85+ cents. Over four days, prices rapidly converged as both platforms digested the same information.

**Finding:** No clear leader. Both platforms were scrambling to process the same shock simultaneously. The t-statistics are nowhere near significant.

### Period 2: The Quiet Summer (June 28 - September 1)

The race settles into a lull. Mamdani is the clear frontrunner, prices stabilize around 70-85 cents. Not much news to react to.

**Finding (15-min intervals):** Surprisingly, *Kalshi leads Polymarket* during this period (0.023, t=2.84). One possible explanation: Kalshi's limited trading hours (before Aug 7) created a pattern where overnight Polymarket moves "caught up" to where Kalshi closed. This is more of a market structure artifact than real information leadership.

### Period 3: Walden & Hochul (September 2-27)

The race heats up. Eric Walden enters, Hochul endorsement rumors swirl. Uncertainty returns.

**Finding (15-min intervals):** **Polymarket clearly leads** (0.365, t=4.71). This is the strongest result in the entire analysis — stronger even than what academic papers found for the 2024 presidential election. When news breaks during this period, it shows up on Polymarket first, and Kalshi follows within 15-30 minutes.

Interestingly, this effect disappears at 30-minute intervals. The information transfer happens fast.

### Period 4: Adams Fallout & Debates (September 28 - October 23)

Eric Adams' indictment fallout, debates, endorsements flying. Lots of news.

**Finding:** No significant leader at either interval. The relationship that was so clear in September seems to break down. Perhaps more arbitrageurs entered the market, closing gaps faster? Or the news flow was more ambiguous?

### Period 5: The Final Stretch (October 24 - November 4)

Last two weeks. Final polls, get-out-the-vote efforts, election day approaches.

**Finding (30-min intervals):** Polymarket leads again (0.153, t=2.05), but weaker than the Walden/Hochul period. At 15-minute intervals, nothing significant — suggesting slower information incorporation, maybe because the outcome felt more certain.

---

## Results Summary

### 15-Minute Intervals

| Period | N | Poly→Kalshi | t-stat | Kalshi→Poly | t-stat |
|--------|--:|------------:|-------:|------------:|-------:|
| Primary Convergence | 248 | 0.019 | 0.94 | 0.042 | 0.22 |
| Quiet Period | 1,825 | -0.120 | -1.88 | 0.023\*\*\* | 2.84 |
| Walden/Hochul | 768 | 0.365\*\*\* | 4.71 | 0.030 | 1.83 |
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

---

## What This Tells Us About Prediction Markets as Journalism

**1. Polymarket is faster — but only when it matters.**

During the Walden/Hochul period, when genuine uncertainty existed and news was breaking, Polymarket processed information significantly faster than Kalshi. A 1% move on Polymarket predicted a 0.37% move on Kalshi within the next 15 minutes.

**2. When nothing's happening, market structure dominates.**

During the quiet summer, the Kalshi→Poly relationship is likely an artifact of Kalshi's trading hours, not real information leadership. The "news" was just prices catching up across time zones and trading sessions.

**3. The relationship isn't constant.**

Unlike the 2024 presidential election (where Polymarket consistently led Kalshi throughout), this smaller NYC race shows leadership shifting based on how much news there is to process and how certain the outcome feels.

**4. Speed depends on how you measure it.**

15-minute intervals capture the Walden/Hochul effect; 30-minute intervals capture the Final Stretch effect. Different timescales tell different stories about how quickly information moves.

---

## Comparison to Academic Benchmarks

The paper "Price Discovery and Trading in Prediction Markets" (Ng, Peng, Tao & Zhou, 2025) found Poly→Kalshi = 0.264 (t=5.60) for the 2024 presidential election — consistent across the entire race.

Our Mamdani findings:
- **Walden/Hochul period:** 0.365 (t=4.71) — *stronger* than the presidential benchmark
- **Other periods:** Mostly insignificant

This suggests that in smaller, less-liquid markets, price discovery leadership is episodic rather than structural. When there's real news to process, Polymarket leads. When there isn't, the relationship breaks down.

---

## Technical Notes

- **Methodology:** VAR(1) model following Ng et al. (2025)
- **Key fix:** Only consecutive time intervals are used. Earlier versions of this analysis incorrectly compared prices across gaps (e.g., overnight), which inflated significance.
- **Data:** ~400k Polymarket trades, ~58k Kalshi trades (April-November 2025)
- **Kalshi hours:** Closed 3-8am ET until August 7, 2025; 24/7 after

---

## Files

- `var_results_15min.txt` — Full 15-minute interval results
- `var_results_30min.txt` — Full 30-minute interval results
- `var_analysis_15min.py` — 15-minute analysis script
- `var_analysis_corrected.py` — 30-minute analysis script
- `kalshi_trades_raw.zip` — Raw Kalshi trade data
- `polymarket_trades_raw.zip` — Raw Polymarket trade data

---

*Analysis conducted December 2025*

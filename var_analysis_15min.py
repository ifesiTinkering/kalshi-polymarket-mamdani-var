"""
VAR(1) Analysis for Polymarket vs Kalshi Price Discovery - 15-MINUTE INTERVALS
Following methodology from "Price Discovery and Trading in Prediction Markets" (Ng et al., 2025)

This version uses 15-minute intervals instead of 30-minute to capture faster price discovery.
"""

import json
import glob
import pandas as pd
import numpy as np
from datetime import datetime, timezone
from statsmodels.tsa.api import VAR
from statsmodels.tsa.stattools import grangercausalitytests
from statsmodels.stats.stattools import durbin_watson
import warnings
warnings.filterwarnings('ignore')

BASE_PATH = "/Users/ifesionubogu/Desktop/PRICE_DISCOVERY_KALSHI_POLY/KALSHI_MAMDANI_TRADES"

# Define chunks with date ranges
CHUNKS = [
    ("chunk1_primary_convergence", "Primary Convergence (Jun 23-27)",
     datetime(2025, 6, 23), datetime(2025, 6, 27, 23, 59)),
    ("chunk2_quiet_period", "Quiet Period (Jun 28 - Sep 1)",
     datetime(2025, 6, 28), datetime(2025, 9, 1, 23, 59)),
    ("chunk3_walden_hochul", "Walden/Hochul (Sep 2-27)",
     datetime(2025, 9, 2), datetime(2025, 9, 27, 23, 59)),
    ("chunk4_adams_debates", "Adams/Debates (Sep 28 - Oct 23)",
     datetime(2025, 9, 28), datetime(2025, 10, 23, 23, 59)),
    ("chunk5_final_stretch", "Final Stretch (Oct 24 - Nov 4)",
     datetime(2025, 10, 24), datetime(2025, 11, 4, 23, 59)),
]


def load_polymarket_trades():
    """Load all Polymarket trades."""
    trades = []
    for f in sorted(glob.glob(f'{BASE_PATH}/polymarket_mamdani_batch*.json')):
        with open(f) as file:
            data = json.load(file)
            for t in data.get('trades', []):
                if t['side'] == 'YES':
                    trades.append({
                        'timestamp': t['timestamp'],
                        'datetime': datetime.utcfromtimestamp(t['timestamp']),
                        'price': t['price'],
                    })
    return pd.DataFrame(trades)


def load_kalshi_trades():
    """Load all Kalshi trades."""
    trades = []
    for f in sorted(glob.glob(f'{BASE_PATH}/kalshi_trades_batch*.json')):
        with open(f) as file:
            data = json.load(file)
            for t in data.get('trades', []):
                dt_str = t['created_time']
                try:
                    dt = datetime.fromisoformat(dt_str.replace('Z', '+00:00'))
                except:
                    dt = datetime.strptime(dt_str, "%Y-%m-%dT%H:%M:%S.%fZ").replace(tzinfo=timezone.utc)

                trades.append({
                    'timestamp': dt.timestamp(),
                    'datetime': dt.replace(tzinfo=None),
                    'price': t['yes_price'] / 100.0,
                })
    return pd.DataFrame(trades)


def create_15min_price_table(poly_df, kalshi_df, start_dt, end_dt):
    """Create 15-minute interval price table for a date range."""

    interval_seconds = 15 * 60  # 15 minutes
    start_ts = start_dt.timestamp()
    end_ts = end_dt.timestamp()

    # Filter to date range
    poly_filt = poly_df[(poly_df['timestamp'] >= start_ts) & (poly_df['timestamp'] <= end_ts)].copy()
    kalshi_filt = kalshi_df[(kalshi_df['timestamp'] >= start_ts) & (kalshi_df['timestamp'] <= end_ts)].copy()

    if len(poly_filt) == 0 or len(kalshi_filt) == 0:
        return None

    # Assign bins
    poly_filt['bin'] = ((poly_filt['timestamp'] - start_ts) // interval_seconds).astype(int)
    kalshi_filt['bin'] = ((kalshi_filt['timestamp'] - start_ts) // interval_seconds).astype(int)

    # Get last price per bin
    poly_last = poly_filt.sort_values('timestamp').groupby('bin').last()[['price']].rename(columns={'price': 'poly_price'})
    kalshi_last = kalshi_filt.sort_values('timestamp').groupby('bin').last()[['price']].rename(columns={'price': 'kalshi_price'})

    # Merge on bin (inner join - only keep bins where both have trades)
    merged = poly_last.join(kalshi_last, how='inner')
    merged = merged.reset_index().sort_values('bin')

    # Calculate bin differences to find consecutive intervals
    merged['bin_diff'] = merged['bin'].diff()

    # Calculate log returns ONLY for consecutive bins
    merged['poly_return'] = np.where(
        merged['bin_diff'] == 1,
        np.log(merged['poly_price'] / merged['poly_price'].shift(1)) * 100,
        np.nan
    )
    merged['kalshi_return'] = np.where(
        merged['bin_diff'] == 1,
        np.log(merged['kalshi_price'] / merged['kalshi_price'].shift(1)) * 100,
        np.nan
    )

    return merged


def run_var_analysis(returns_df):
    """Run VAR(1) analysis on returns data."""

    # Drop NaN
    clean = returns_df[['poly_return', 'kalshi_return']].dropna()
    clean.columns = ['R_Poly', 'R_Kalshi']

    n_obs = len(clean)
    if n_obs < 20:
        return None

    # Fit VAR(1)
    model = VAR(clean)
    results = model.fit(maxlags=1, ic=None)

    params = results.params
    pvalues = results.pvalues
    stderr = results.stderr

    # Extract key coefficients
    poly_to_kalshi = params.loc['L1.R_Poly', 'R_Kalshi']
    poly_to_kalshi_t = poly_to_kalshi / stderr.loc['L1.R_Poly', 'R_Kalshi']
    poly_to_kalshi_p = pvalues.loc['L1.R_Poly', 'R_Kalshi']

    kalshi_to_poly = params.loc['L1.R_Kalshi', 'R_Poly']
    kalshi_to_poly_t = kalshi_to_poly / stderr.loc['L1.R_Kalshi', 'R_Poly']
    kalshi_to_poly_p = pvalues.loc['L1.R_Kalshi', 'R_Poly']

    # Own-lag
    poly_own = params.loc['L1.R_Poly', 'R_Poly']
    kalshi_own = params.loc['L1.R_Kalshi', 'R_Kalshi']

    # R²
    resid_poly = results.resid['R_Poly'].values
    resid_kalshi = results.resid['R_Kalshi'].values
    y_poly = clean['R_Poly'].values[1:]
    y_kalshi = clean['R_Kalshi'].values[1:]

    r2_poly = 1 - np.sum(resid_poly**2) / np.sum((y_poly - np.mean(y_poly))**2)
    r2_kalshi = 1 - np.sum(resid_kalshi**2) / np.sum((y_kalshi - np.mean(y_kalshi))**2)

    # Durbin-Watson
    dw_poly = durbin_watson(resid_poly)
    dw_kalshi = durbin_watson(resid_kalshi)

    # Granger tests
    gc_poly_kalshi = grangercausalitytests(clean[['R_Kalshi', 'R_Poly']], maxlag=1, verbose=False)
    gc_kalshi_poly = grangercausalitytests(clean[['R_Poly', 'R_Kalshi']], maxlag=1, verbose=False)

    granger_poly_kalshi_f = gc_poly_kalshi[1][0]['ssr_ftest'][0]
    granger_poly_kalshi_p = gc_poly_kalshi[1][0]['ssr_ftest'][1]
    granger_kalshi_poly_f = gc_kalshi_poly[1][0]['ssr_ftest'][0]
    granger_kalshi_poly_p = gc_kalshi_poly[1][0]['ssr_ftest'][1]

    return {
        'n_obs': n_obs - 1,
        'poly_to_kalshi': poly_to_kalshi,
        'poly_to_kalshi_t': poly_to_kalshi_t,
        'poly_to_kalshi_p': poly_to_kalshi_p,
        'kalshi_to_poly': kalshi_to_poly,
        'kalshi_to_poly_t': kalshi_to_poly_t,
        'kalshi_to_poly_p': kalshi_to_poly_p,
        'poly_own': poly_own,
        'kalshi_own': kalshi_own,
        'r2_poly': r2_poly,
        'r2_kalshi': r2_kalshi,
        'dw_poly': dw_poly,
        'dw_kalshi': dw_kalshi,
        'granger_poly_kalshi_f': granger_poly_kalshi_f,
        'granger_poly_kalshi_p': granger_poly_kalshi_p,
        'granger_kalshi_poly_f': granger_kalshi_poly_f,
        'granger_kalshi_poly_p': granger_kalshi_poly_p,
    }


def sig_stars(p):
    if p < 0.01: return "***"
    if p < 0.05: return "**"
    if p < 0.10: return "*"
    return ""


def print_results(chunk_name, results, output_file):
    """Print and save VAR results."""

    lines = []
    lines.append("="*70)
    lines.append(f"VAR(1) Results: {chunk_name}")
    lines.append("="*70)
    lines.append(f"Consecutive 15-min observations: {results['n_obs']}")
    lines.append("")

    lines.append("Kalshi Return Equation: R^K_t = c + φ₁*R^K_{t-1} + φ₂*R^P_{t-1} + u_t")
    lines.append("-" * 60)
    lines.append(f"  L1.R_Poly (Poly→Kalshi): {results['poly_to_kalshi']:8.4f}{sig_stars(results['poly_to_kalshi_p'])}  (t={results['poly_to_kalshi_t']:6.2f}, p={results['poly_to_kalshi_p']:.4f})")
    lines.append(f"  L1.R_Kalshi (own-lag):   {results['kalshi_own']:8.4f}")
    lines.append(f"  R²: {results['r2_kalshi']:.4f}    DW: {results['dw_kalshi']:.4f}")
    lines.append("")

    lines.append("Polymarket Return Equation: R^P_t = c + φ₁*R^K_{t-1} + φ₂*R^P_{t-1} + u_t")
    lines.append("-" * 60)
    lines.append(f"  L1.R_Kalshi (Kalshi→Poly): {results['kalshi_to_poly']:8.4f}{sig_stars(results['kalshi_to_poly_p'])}  (t={results['kalshi_to_poly_t']:6.2f}, p={results['kalshi_to_poly_p']:.4f})")
    lines.append(f"  L1.R_Poly (own-lag):       {results['poly_own']:8.4f}")
    lines.append(f"  R²: {results['r2_poly']:.4f}    DW: {results['dw_poly']:.4f}")
    lines.append("")

    lines.append("Granger Causality Tests:")
    lines.append("-" * 60)
    lines.append(f"  Poly→Kalshi: F={results['granger_poly_kalshi_f']:.4f}, p={results['granger_poly_kalshi_p']:.4f} {sig_stars(results['granger_poly_kalshi_p'])}")
    lines.append(f"  Kalshi→Poly: F={results['granger_kalshi_poly_f']:.4f}, p={results['granger_kalshi_poly_p']:.4f} {sig_stars(results['granger_kalshi_poly_p'])}")
    lines.append("")

    lines.append("Interpretation:")
    lines.append("-" * 60)
    if results['poly_to_kalshi_p'] < 0.05 and results['kalshi_to_poly_p'] >= 0.05:
        lines.append(f"  ✓ POLYMARKET LEADS KALSHI")
        lines.append(f"    A 1% Poly return predicts {results['poly_to_kalshi']:.2f}% Kalshi return next period")
    elif results['kalshi_to_poly_p'] < 0.05 and results['poly_to_kalshi_p'] >= 0.05:
        lines.append(f"  ✓ KALSHI LEADS POLYMARKET")
        lines.append(f"    A 1% Kalshi return predicts {results['kalshi_to_poly']:.2f}% Poly return next period")
    elif results['poly_to_kalshi_p'] < 0.05 and results['kalshi_to_poly_p'] < 0.05:
        lines.append(f"  ⟺ BIDIRECTIONAL price discovery")
    else:
        lines.append(f"  ○ No significant lead-lag relationship")
    lines.append("")

    output = "\n".join(lines)
    print(output)
    output_file.write(output + "\n")


def main():
    output_path = f"{BASE_PATH}/var_results_15min.txt"

    print("Loading trade data...")
    poly_df = load_polymarket_trades()
    kalshi_df = load_kalshi_trades()
    print(f"  Polymarket: {len(poly_df)} YES trades")
    print(f"  Kalshi: {len(kalshi_df)} trades")

    with open(output_path, 'w') as f:
        header = """
======================================================================
VAR(1) Price Discovery Analysis: Polymarket vs Kalshi
NYC Mayoral Election - Mamdani Market
Following: Ng, Peng, Tao, Zhou (2025)

*** 15-MINUTE INTERVALS (vs 30-min in corrected analysis) ***
*** Only consecutive intervals used ***
======================================================================
"""
        print(header)
        f.write(header + "\n")

        all_results = {}

        for chunk_id, chunk_name, start_dt, end_dt in CHUNKS:
            print(f"\nProcessing: {chunk_name}...")
            f.write(f"\nProcessing: {chunk_name}...\n")

            try:
                price_table = create_15min_price_table(poly_df, kalshi_df, start_dt, end_dt)

                if price_table is None or len(price_table) < 20:
                    msg = f"  Insufficient data for {chunk_name}"
                    print(msg)
                    f.write(msg + "\n")
                    continue

                results = run_var_analysis(price_table)

                if results:
                    all_results[chunk_id] = results
                    print_results(chunk_name, results, f)

            except Exception as e:
                import traceback
                msg = f"  ERROR: {str(e)}"
                print(msg)
                f.write(msg + "\n")
                traceback.print_exc()

        # Summary table
        summary = []
        summary.append("\n" + "="*85)
        summary.append("SUMMARY TABLE: Cross-Market Lead-Lag Coefficients (15-min intervals)")
        summary.append("="*85)
        summary.append(f"{'Chunk':<35} {'N':>6} {'Poly→Kalshi':>12} {'t-stat':>8} {'Kalshi→Poly':>12} {'t-stat':>8}")
        summary.append("-"*85)

        for chunk_id, chunk_name, _, _ in CHUNKS:
            if chunk_id in all_results:
                r = all_results[chunk_id]
                pk = r['poly_to_kalshi']
                t_pk = r['poly_to_kalshi_t']
                kp = r['kalshi_to_poly']
                t_kp = r['kalshi_to_poly_t']

                pk_stars = sig_stars(r['poly_to_kalshi_p'])
                kp_stars = sig_stars(r['kalshi_to_poly_p'])

                summary.append(f"{chunk_name:<35} {r['n_obs']:>6} {pk:>9.4f}{pk_stars:<3} {t_pk:>8.2f} {kp:>9.4f}{kp_stars:<3} {t_kp:>8.2f}")

        summary.append("-"*85)
        summary.append("Significance: *** p<0.01, ** p<0.05, * p<0.10")
        summary.append("")
        summary.append("Comparison with 30-min results:")
        summary.append("  30-min Final Stretch: Poly→Kalshi = 0.1525** (t=2.05)")
        summary.append("")
        summary.append("Paper benchmark (2024 Election, 30-min):")
        summary.append("  Poly→Kalshi: 0.2642*** (t=5.60)")
        summary.append("  Kalshi→Poly: 0.0055    (t=0.11)")

        summary_text = "\n".join(summary)
        print(summary_text)
        f.write(summary_text + "\n")

        print(f"\n\nResults saved to: {output_path}")


if __name__ == "__main__":
    main()

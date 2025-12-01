"""
VAR(1) Analysis for Polymarket vs Kalshi Price Discovery - CORRECTED
Following methodology from "Price Discovery and Trading in Prediction Markets" (Ng et al., 2025)

IMPORTANT: Only calculates returns between CONSECUTIVE time intervals.
Non-consecutive intervals (gaps) are treated as breaks in the series.
"""

import pandas as pd
import numpy as np
from statsmodels.tsa.api import VAR
from statsmodels.tsa.stattools import grangercausalitytests
from statsmodels.stats.stattools import durbin_watson
import warnings
warnings.filterwarnings('ignore')

# Define chunks
CHUNKS = [
    ("chunk1_primary_convergence", "Primary Convergence (Jun 23-27)", "var_price_table_chunk1_primary_convergence.csv"),
    ("chunk2_quiet_period", "Quiet Period (Jun 28 - Sep 1)", "var_price_table_chunk2_quiet_period.csv"),
    ("chunk3_walden_hochul", "Walden/Hochul (Sep 2-27)", "var_price_table_chunk3_walden_hochul.csv"),
    ("chunk4_adams_debates", "Adams/Debates (Sep 28 - Oct 23)", "var_price_table_chunk4_adams_debates.csv"),
    ("chunk5_final_stretch", "Final Stretch (Oct 24 - Nov 4)", "var_price_table_chunk5_final_stretch.csv"),
]

BASE_PATH = "/Users/ifesionubogu/Desktop/PRICE_DISCOVERY_KALSHI_POLY/KALSHI_MAMDANI_TRADES"


def prepare_returns_correctly(csv_path):
    """
    Load data and calculate returns ONLY for consecutive intervals.
    This is critical - comparing prices across gaps gives spurious results.
    """
    df = pd.read_csv(csv_path)
    df = df.sort_values('bin').reset_index(drop=True)

    # Calculate bin differences to identify consecutive intervals
    df['bin_diff'] = df['bin'].diff()

    # Only calculate returns where bins are consecutive (diff = 1)
    df['poly_return'] = np.where(
        df['bin_diff'] == 1,
        np.log(df['polymarket_price'] / df['polymarket_price'].shift(1)) * 100,
        np.nan
    )
    df['kalshi_return'] = np.where(
        df['bin_diff'] == 1,
        np.log(df['kalshi_price'] / df['kalshi_price'].shift(1)) * 100,
        np.nan
    )

    # Drop rows with NaN returns
    returns_df = df[['poly_return', 'kalshi_return']].dropna()
    returns_df.columns = ['R_Poly', 'R_Kalshi']

    return returns_df, df


def run_var_analysis(csv_path, chunk_name):
    """Run VAR(1) analysis on correctly-prepared data."""

    returns_df, raw_df = prepare_returns_correctly(csv_path)
    n_obs = len(returns_df)

    if n_obs < 20:
        print(f"  WARNING: Only {n_obs} consecutive observations - may be insufficient")
        if n_obs < 10:
            return None

    # Fit VAR(1) - order as in paper: [R_Poly, R_Kalshi]
    model = VAR(returns_df)
    results = model.fit(maxlags=1, ic=None)

    # Extract from DataFrame results
    params = results.params
    pvalues = results.pvalues
    stderr = results.stderr

    # Cross-market coefficients (what we care about)
    # Poly equation: effect of L1.R_Kalshi on R_Poly (does Kalshi lead Poly?)
    # Kalshi equation: effect of L1.R_Poly on R_Kalshi (does Poly lead Kalshi?)

    poly_to_kalshi = params.loc['L1.R_Poly', 'R_Kalshi']
    poly_to_kalshi_se = stderr.loc['L1.R_Poly', 'R_Kalshi']
    poly_to_kalshi_t = poly_to_kalshi / poly_to_kalshi_se
    poly_to_kalshi_p = pvalues.loc['L1.R_Poly', 'R_Kalshi']

    kalshi_to_poly = params.loc['L1.R_Kalshi', 'R_Poly']
    kalshi_to_poly_se = stderr.loc['L1.R_Kalshi', 'R_Poly']
    kalshi_to_poly_t = kalshi_to_poly / kalshi_to_poly_se
    kalshi_to_poly_p = pvalues.loc['L1.R_Kalshi', 'R_Poly']

    # Own-lag coefficients
    poly_own = params.loc['L1.R_Poly', 'R_Poly']
    kalshi_own = params.loc['L1.R_Kalshi', 'R_Kalshi']

    # R² (from residuals)
    resid_poly = results.resid['R_Poly'].values
    resid_kalshi = results.resid['R_Kalshi'].values
    y_poly = returns_df['R_Poly'].values[1:]
    y_kalshi = returns_df['R_Kalshi'].values[1:]

    r2_poly = 1 - np.sum(resid_poly**2) / np.sum((y_poly - np.mean(y_poly))**2)
    r2_kalshi = 1 - np.sum(resid_kalshi**2) / np.sum((y_kalshi - np.mean(y_kalshi))**2)

    # Durbin-Watson
    dw_poly = durbin_watson(resid_poly)
    dw_kalshi = durbin_watson(resid_kalshi)

    return {
        'n_obs': n_obs - 1,  # VAR uses n-1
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
        'returns_df': returns_df,
    }


def print_results(chunk_name, results):
    """Print VAR results in paper-style format."""
    print(f"\n{'='*70}")
    print(f"VAR(1) Results: {chunk_name}")
    print(f"{'='*70}")
    print(f"Consecutive 30-min observations: {results['n_obs']}")
    print()

    def sig_stars(p):
        if p < 0.01: return "***"
        if p < 0.05: return "**"
        if p < 0.10: return "*"
        return ""

    # Kalshi Equation
    print("Kalshi Return Equation: R^K_t = c + φ₁*R^K_{t-1} + φ₂*R^P_{t-1} + u_t")
    print("-" * 60)
    print(f"  L1.R_Poly (Poly→Kalshi): {results['poly_to_kalshi']:8.4f}{sig_stars(results['poly_to_kalshi_p'])}  (t={results['poly_to_kalshi_t']:6.2f}, p={results['poly_to_kalshi_p']:.4f})")
    print(f"  L1.R_Kalshi (own-lag):   {results['kalshi_own']:8.4f}")
    print(f"  R²: {results['r2_kalshi']:.4f}    DW: {results['dw_kalshi']:.4f}")
    print()

    # Polymarket Equation
    print("Polymarket Return Equation: R^P_t = c + φ₁*R^K_{t-1} + φ₂*R^P_{t-1} + u_t")
    print("-" * 60)
    print(f"  L1.R_Kalshi (Kalshi→Poly): {results['kalshi_to_poly']:8.4f}{sig_stars(results['kalshi_to_poly_p'])}  (t={results['kalshi_to_poly_t']:6.2f}, p={results['kalshi_to_poly_p']:.4f})")
    print(f"  L1.R_Poly (own-lag):       {results['poly_own']:8.4f}")
    print(f"  R²: {results['r2_poly']:.4f}    DW: {results['dw_poly']:.4f}")
    print()

    # Interpretation
    print("Price Discovery Interpretation:")
    print("-" * 60)

    if results['poly_to_kalshi_p'] < 0.05 and results['kalshi_to_poly_p'] >= 0.05:
        print(f"  ✓ POLYMARKET LEADS KALSHI")
        print(f"    A 1% Polymarket return predicts {results['poly_to_kalshi']:.2f}% Kalshi return next period")
    elif results['kalshi_to_poly_p'] < 0.05 and results['poly_to_kalshi_p'] >= 0.05:
        print(f"  ✓ KALSHI LEADS POLYMARKET")
        print(f"    A 1% Kalshi return predicts {results['kalshi_to_poly']:.2f}% Polymarket return next period")
    elif results['poly_to_kalshi_p'] < 0.05 and results['kalshi_to_poly_p'] < 0.05:
        print(f"  ⟺ BIDIRECTIONAL price discovery")
        print(f"    Poly→Kalshi: {results['poly_to_kalshi']:.4f} | Kalshi→Poly: {results['kalshi_to_poly']:.4f}")
    else:
        print(f"  ○ No significant lead-lag relationship")


def run_granger_test(returns_df, chunk_name):
    """Run Granger causality tests."""
    print(f"\nGranger Causality Tests:")
    print("-" * 60)

    # Does Poly Granger-cause Kalshi?
    print("H0: Polymarket does NOT Granger-cause Kalshi")
    gc1 = grangercausalitytests(returns_df[['R_Kalshi', 'R_Poly']], maxlag=1, verbose=False)
    f_stat = gc1[1][0]['ssr_ftest'][0]
    p_val = gc1[1][0]['ssr_ftest'][1]
    sig = "***" if p_val < 0.01 else ("**" if p_val < 0.05 else ("*" if p_val < 0.10 else ""))
    print(f"  F = {f_stat:.4f}, p = {p_val:.4f} {sig}")
    if p_val < 0.05:
        print("  => REJECT H0: Polymarket Granger-causes Kalshi")
    else:
        print("  => Fail to reject H0")

    print()

    # Does Kalshi Granger-cause Poly?
    print("H0: Kalshi does NOT Granger-cause Polymarket")
    gc2 = grangercausalitytests(returns_df[['R_Poly', 'R_Kalshi']], maxlag=1, verbose=False)
    f_stat = gc2[1][0]['ssr_ftest'][0]
    p_val = gc2[1][0]['ssr_ftest'][1]
    sig = "***" if p_val < 0.01 else ("**" if p_val < 0.05 else ("*" if p_val < 0.10 else ""))
    print(f"  F = {f_stat:.4f}, p = {p_val:.4f} {sig}")
    if p_val < 0.05:
        print("  => REJECT H0: Kalshi Granger-causes Polymarket")
    else:
        print("  => Fail to reject H0")


def main():
    print("="*70)
    print("VAR(1) Price Discovery Analysis: Polymarket vs Kalshi")
    print("NYC Mayoral Election - Mamdani Market")
    print("Following: Ng, Peng, Tao, Zhou (2025)")
    print()
    print("*** CORRECTED: Only using consecutive 30-min intervals ***")
    print("="*70)

    all_results = {}

    for chunk_id, chunk_name, csv_file in CHUNKS:
        csv_path = f"{BASE_PATH}/{csv_file}"
        print(f"\nProcessing: {chunk_name}...")

        try:
            results = run_var_analysis(csv_path, chunk_name)
            if results:
                all_results[chunk_id] = results
                print_results(chunk_name, results)
                run_granger_test(results['returns_df'], chunk_name)
        except FileNotFoundError:
            print(f"  ERROR: File not found: {csv_file}")
        except Exception as e:
            import traceback
            print(f"  ERROR: {str(e)}")
            traceback.print_exc()

    # Summary table
    print("\n" + "="*70)
    print("SUMMARY TABLE: Cross-Market Lead-Lag Coefficients")
    print("="*70)
    print(f"{'Chunk':<35} {'N':>6} {'Poly→Kalshi':>12} {'t-stat':>8} {'Kalshi→Poly':>12} {'t-stat':>8}")
    print("-"*85)

    for chunk_id, chunk_name, _ in CHUNKS:
        if chunk_id in all_results:
            r = all_results[chunk_id]
            pk = r['poly_to_kalshi']
            t_pk = r['poly_to_kalshi_t']
            kp = r['kalshi_to_poly']
            t_kp = r['kalshi_to_poly_t']

            pk_stars = "***" if r['poly_to_kalshi_p'] < 0.01 else ("**" if r['poly_to_kalshi_p'] < 0.05 else ("*" if r['poly_to_kalshi_p'] < 0.10 else ""))
            kp_stars = "***" if r['kalshi_to_poly_p'] < 0.01 else ("**" if r['kalshi_to_poly_p'] < 0.05 else ("*" if r['kalshi_to_poly_p'] < 0.10 else ""))

            print(f"{chunk_name:<35} {r['n_obs']:>6} {pk:>9.4f}{pk_stars:<3} {t_pk:>8.2f} {kp:>9.4f}{kp_stars:<3} {t_kp:>8.2f}")

    print("-"*85)
    print("Significance: *** p<0.01, ** p<0.05, * p<0.10")
    print()
    print("Paper benchmark (2024 Election, Table 5):")
    print("  Poly→Kalshi: 0.2642*** (t=5.60)")
    print("  Kalshi→Poly: 0.0055    (t=0.11)")


if __name__ == "__main__":
    main()

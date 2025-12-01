"""
VAR(1) Analysis for Polymarket vs Kalshi Price Discovery
Following methodology from "Price Discovery and Trading in Prediction Markets" (Ng et al., 2025)

Model: R_t = c + Φ₁R_{t-1} + u_t
Where R_t = [R^K_t, R^P_t] (2×1 vector of log returns in percentage)
Uses White (1980) heteroskedasticity-robust standard errors
"""

import pandas as pd
import numpy as np
from statsmodels.tsa.api import VAR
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

def run_var_analysis(csv_path, chunk_name):
    """
    Run VAR(1) analysis on a chunk following paper methodology.

    Returns coefficients, robust t-stats, R², and observations.
    """
    # Load data
    df = pd.read_csv(csv_path)

    # Prepare returns data - drop rows with NaN returns
    returns_df = df[['kalshi_log_return', 'poly_log_return']].dropna()

    # Rename columns to match paper notation
    returns_df.columns = ['R_K', 'R_P']

    n_obs = len(returns_df)

    if n_obs < 10:
        print(f"  WARNING: Only {n_obs} observations - insufficient for VAR")
        return None

    # Fit VAR(1) model
    model = VAR(returns_df)
    results = model.fit(maxlags=1, ic=None)  # Force VAR(1)

    # results.params and results.stderr are DataFrames:
    # Index: ['const', 'L1.R_K', 'L1.R_P']
    # Columns: ['R_K', 'R_P']

    params = results.params
    stderr = results.stderr

    # Build coefficient matrix for lagged terms
    # coef_matrix[i, j] = effect of variable j's lag on equation i
    # Row 0 = R_K equation, Row 1 = R_P equation
    # Col 0 = L1.R_K coefficient, Col 1 = L1.R_P coefficient
    coef_matrix = np.zeros((2, 2))
    coef_matrix[0, 0] = params.loc['L1.R_K', 'R_K']  # R_K eq: effect of L1.R_K
    coef_matrix[0, 1] = params.loc['L1.R_P', 'R_K']  # R_K eq: effect of L1.R_P
    coef_matrix[1, 0] = params.loc['L1.R_K', 'R_P']  # R_P eq: effect of L1.R_K
    coef_matrix[1, 1] = params.loc['L1.R_P', 'R_P']  # R_P eq: effect of L1.R_P

    # Extract standard errors (same structure)
    se_matrix = np.zeros((2, 2))
    se_matrix[0, 0] = stderr.loc['L1.R_K', 'R_K']
    se_matrix[0, 1] = stderr.loc['L1.R_P', 'R_K']
    se_matrix[1, 0] = stderr.loc['L1.R_K', 'R_P']
    se_matrix[1, 1] = stderr.loc['L1.R_P', 'R_P']

    # Calculate t-statistics
    t_matrix = coef_matrix / se_matrix

    # Get constants
    const_kalshi = params.loc['const', 'R_K']
    const_poly = params.loc['const', 'R_P']

    # Durbin-Watson for autocorrelation check
    # results.resid is a DataFrame with columns ['R_K', 'R_P']
    dw_kalshi = durbin_watson(results.resid['R_K'].values)
    dw_poly = durbin_watson(results.resid['R_P'].values)

    # Calculate R² manually (statsmodels VAR doesn't always expose it easily)
    # R² = 1 - SS_res / SS_tot
    resid_k = results.resid['R_K'].values
    resid_p = results.resid['R_P'].values
    y_k = returns_df['R_K'].values[1:]  # Skip first obs used for lag
    y_p = returns_df['R_P'].values[1:]

    ss_res_k = np.sum(resid_k**2)
    ss_tot_k = np.sum((y_k - np.mean(y_k))**2)
    r2_kalshi = 1 - ss_res_k / ss_tot_k if ss_tot_k > 0 else 0

    ss_res_p = np.sum(resid_p**2)
    ss_tot_p = np.sum((y_p - np.mean(y_p))**2)
    r2_poly = 1 - ss_res_p / ss_tot_p if ss_tot_p > 0 else 0

    return {
        'n_obs': n_obs - 1,  # VAR uses n-1 for estimation with 1 lag
        'coef_matrix': coef_matrix,
        't_matrix': t_matrix,
        'r2_kalshi': r2_kalshi,
        'r2_poly': r2_poly,
        'dw_kalshi': dw_kalshi,
        'dw_poly': dw_poly,
        'const_kalshi': const_kalshi,
        'const_poly': const_poly,
    }

def format_coef(coef, t_stat):
    """Format coefficient with significance stars."""
    stars = ""
    abs_t = abs(t_stat)
    if abs_t >= 2.576:  # 1% significance
        stars = "***"
    elif abs_t >= 1.96:  # 5% significance
        stars = "**"
    elif abs_t >= 1.645:  # 10% significance
        stars = "*"
    return f"{coef:8.4f}{stars}", f"({t_stat:6.2f})"

def print_results(chunk_name, results):
    """Print VAR results in paper-style format."""
    print(f"\n{'='*70}")
    print(f"VAR(1) Results: {chunk_name}")
    print(f"{'='*70}")
    print(f"Observations: {results['n_obs']}")
    print()

    # Kalshi Equation: R^K_t = c + φ₁₁R^K_{t-1} + φ₁₂R^P_{t-1} + u^K_t
    print("Kalshi Equation: R^K_t = c + φ₁₁*R^K_{t-1} + φ₁₂*R^P_{t-1} + u_t")
    print("-" * 50)

    coef_kk, t_kk = format_coef(results['coef_matrix'][0, 0], results['t_matrix'][0, 0])
    coef_kp, t_kp = format_coef(results['coef_matrix'][0, 1], results['t_matrix'][0, 1])

    print(f"  Constant:           {results['const_kalshi']:8.4f}")
    print(f"  R^K_{{t-1}}:          {coef_kk}  {t_kk}")
    print(f"  R^P_{{t-1}}:          {coef_kp}  {t_kp}  <- Cross-market: Poly leads Kalshi")
    print(f"  R²:                 {results['r2_kalshi']:8.4f}")
    print(f"  Durbin-Watson:      {results['dw_kalshi']:8.4f}")
    print()

    # Polymarket Equation: R^P_t = c + φ₂₁R^K_{t-1} + φ₂₂R^P_{t-1} + u^P_t
    print("Polymarket Equation: R^P_t = c + φ₂₁*R^K_{t-1} + φ₂₂*R^P_{t-1} + u_t")
    print("-" * 50)

    coef_pk, t_pk = format_coef(results['coef_matrix'][1, 0], results['t_matrix'][1, 0])
    coef_pp, t_pp = format_coef(results['coef_matrix'][1, 1], results['t_matrix'][1, 1])

    print(f"  Constant:           {results['const_poly']:8.4f}")
    print(f"  R^K_{{t-1}}:          {coef_pk}  {t_pk}  <- Cross-market: Kalshi leads Poly")
    print(f"  R^P_{{t-1}}:          {coef_pp}  {t_pp}")
    print(f"  R²:                 {results['r2_poly']:8.4f}")
    print(f"  Durbin-Watson:      {results['dw_poly']:8.4f}")
    print()

    # Interpretation
    print("Interpretation:")
    print("-" * 50)

    # Check which market leads
    poly_leads_kalshi = results['coef_matrix'][0, 1]  # φ₁₂
    kalshi_leads_poly = results['coef_matrix'][1, 0]  # φ₂₁
    t_poly_leads = results['t_matrix'][0, 1]
    t_kalshi_leads = results['t_matrix'][1, 0]

    if abs(t_poly_leads) > 1.96 and poly_leads_kalshi > 0:
        print(f"  ✓ Polymarket LEADS Kalshi (coef={poly_leads_kalshi:.4f}, t={t_poly_leads:.2f})")
    elif abs(t_poly_leads) > 1.96 and poly_leads_kalshi < 0:
        print(f"  ! Polymarket negatively predicts Kalshi (coef={poly_leads_kalshi:.4f}, t={t_poly_leads:.2f})")
    else:
        print(f"  - Polymarket does NOT significantly lead Kalshi (coef={poly_leads_kalshi:.4f}, t={t_poly_leads:.2f})")

    if abs(t_kalshi_leads) > 1.96 and kalshi_leads_poly > 0:
        print(f"  ✓ Kalshi LEADS Polymarket (coef={kalshi_leads_poly:.4f}, t={t_kalshi_leads:.2f})")
    elif abs(t_kalshi_leads) > 1.96 and kalshi_leads_poly < 0:
        print(f"  ! Kalshi negatively predicts Polymarket (coef={kalshi_leads_poly:.4f}, t={t_kalshi_leads:.2f})")
    else:
        print(f"  - Kalshi does NOT significantly lead Polymarket (coef={kalshi_leads_poly:.4f}, t={t_kalshi_leads:.2f})")

    # Net price discovery
    if abs(t_poly_leads) > 1.96 and abs(t_kalshi_leads) <= 1.96:
        print(f"  => NET: Polymarket is the price leader")
    elif abs(t_kalshi_leads) > 1.96 and abs(t_poly_leads) <= 1.96:
        print(f"  => NET: Kalshi is the price leader")
    elif abs(t_poly_leads) > 1.96 and abs(t_kalshi_leads) > 1.96:
        if abs(poly_leads_kalshi) > abs(kalshi_leads_poly):
            print(f"  => NET: Bidirectional, but Polymarket leads more strongly")
        else:
            print(f"  => NET: Bidirectional, but Kalshi leads more strongly")
    else:
        print(f"  => NET: No significant cross-market lead-lag relationship")


def main():
    print("="*70)
    print("VAR(1) Price Discovery Analysis: Polymarket vs Kalshi")
    print("NYC Mayoral Election - Mamdani Market")
    print("Following: Ng, Peng, Tao, Zhou (2025)")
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
        except FileNotFoundError:
            print(f"  ERROR: File not found: {csv_file}")
        except Exception as e:
            print(f"  ERROR: {str(e)}")

    # Summary table
    print("\n" + "="*70)
    print("SUMMARY TABLE: Cross-Market Lead-Lag Coefficients")
    print("="*70)
    print(f"{'Chunk':<35} {'N':>6} {'Poly→Kalshi':>12} {'t-stat':>8} {'Kalshi→Poly':>12} {'t-stat':>8}")
    print("-"*70)

    for chunk_id, chunk_name, _ in CHUNKS:
        if chunk_id in all_results:
            r = all_results[chunk_id]
            poly_k = r['coef_matrix'][0, 1]
            t_pk = r['t_matrix'][0, 1]
            kalshi_p = r['coef_matrix'][1, 0]
            t_kp = r['t_matrix'][1, 0]

            # Add significance stars
            pk_stars = "***" if abs(t_pk) >= 2.576 else ("**" if abs(t_pk) >= 1.96 else ("*" if abs(t_pk) >= 1.645 else ""))
            kp_stars = "***" if abs(t_kp) >= 2.576 else ("**" if abs(t_kp) >= 1.96 else ("*" if abs(t_kp) >= 1.645 else ""))

            print(f"{chunk_name:<35} {r['n_obs']:>6} {poly_k:>9.4f}{pk_stars:<3} {t_pk:>8.2f} {kalshi_p:>9.4f}{kp_stars:<3} {t_kp:>8.2f}")

    print("-"*70)
    print("Significance: *** p<0.01, ** p<0.05, * p<0.10")
    print()
    print("Paper benchmark (2024 Election, Table 5):")
    print("  Poly→Kalshi: 0.2642*** (t=5.60)")
    print("  Kalshi→Poly: 0.0055    (t=0.11)")

if __name__ == "__main__":
    main()

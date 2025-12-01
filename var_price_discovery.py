#!/usr/bin/env python3
"""
VAR Price Discovery Analysis for Polymarket vs Kalshi
Based on methodology from: "Price Discovery and Trading in Prediction Markets"
(Ng, Peng, Tao, Zhou - November 2025)

This script performs:
1. Stationarity tests (ADF)
2. VAR model estimation
3. Granger causality tests
4. Impulse response functions
"""

import pandas as pd
import numpy as np
from statsmodels.tsa.api import VAR
from statsmodels.tsa.stattools import adfuller, grangercausalitytests
from statsmodels.stats.stattools import durbin_watson
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings('ignore')

def load_and_prepare_data(filepath):
    """Load VAR-ready price table and prepare for analysis."""
    df = pd.read_csv(filepath)
    df['interval_start'] = pd.to_datetime(df['interval_start'])

    # Use log returns (as in the paper)
    returns = df[['interval_start', 'polymarket_log_return', 'kalshi_log_return']].copy()
    returns = returns.dropna()
    returns = returns.set_index('interval_start')
    returns.columns = ['R_Poly', 'R_Kalshi']

    return returns, df


def adf_test(series, name):
    """Augmented Dickey-Fuller test for stationarity."""
    result = adfuller(series.dropna(), autolag='AIC')
    print(f"\nADF Test for {name}:")
    print(f"  Test Statistic: {result[0]:.4f}")
    print(f"  p-value: {result[1]:.4f}")
    print(f"  Critical Values:")
    for key, value in result[4].items():
        print(f"    {key}: {value:.4f}")

    if result[1] < 0.05:
        print(f"  => Series is STATIONARY (reject H0)")
    else:
        print(f"  => Series is NON-STATIONARY (fail to reject H0)")

    return result[1] < 0.05


def estimate_var(returns, maxlags=5):
    """Estimate VAR model with optimal lag selection."""
    model = VAR(returns)

    # Lag selection
    print("\n" + "="*60)
    print("LAG ORDER SELECTION")
    print("="*60)
    lag_order = model.select_order(maxlags=maxlags)
    print(lag_order.summary())

    # Use BIC-selected lag (as in the paper)
    optimal_lag = lag_order.bic
    print(f"\nUsing BIC-optimal lag: {optimal_lag}")

    # Fit VAR
    var_result = model.fit(optimal_lag)

    print("\n" + "="*60)
    print("VAR ESTIMATION RESULTS")
    print("="*60)
    print(var_result.summary())

    return var_result, optimal_lag


def granger_causality_test(returns, maxlag=1):
    """
    Test Granger causality in both directions.
    H0: X does not Granger-cause Y
    """
    print("\n" + "="*60)
    print("GRANGER CAUSALITY TESTS")
    print("="*60)

    print("\n--- Does Polymarket Granger-cause Kalshi? ---")
    print("(H0: Polymarket returns do NOT predict Kalshi returns)")
    gc_poly_to_kalshi = grangercausalitytests(
        returns[['R_Kalshi', 'R_Poly']],
        maxlag=maxlag,
        verbose=True
    )

    print("\n--- Does Kalshi Granger-cause Polymarket? ---")
    print("(H0: Kalshi returns do NOT predict Polymarket returns)")
    gc_kalshi_to_poly = grangercausalitytests(
        returns[['R_Poly', 'R_Kalshi']],
        maxlag=maxlag,
        verbose=True
    )

    return gc_poly_to_kalshi, gc_kalshi_to_poly


def plot_impulse_response(var_result, periods=6, output_file='irf_plot.png'):
    """Plot impulse response functions."""
    irf = var_result.irf(periods=periods)

    fig, axes = plt.subplots(2, 2, figsize=(12, 10))

    # Get IRF data
    irf_data = irf.irfs
    stderr = irf.stderr()

    # Variable names
    names = var_result.names

    for i, response_var in enumerate(names):
        for j, shock_var in enumerate(names):
            ax = axes[i, j]

            # IRF values
            irf_values = irf_data[:, i, j]

            # Plot
            ax.plot(range(periods+1), irf_values, 'b-', linewidth=2, label='IRF')
            ax.axhline(y=0, color='k', linestyle='--', alpha=0.5)

            # Confidence bands (approximate)
            if stderr is not None:
                se = stderr[:, i, j]
                ax.fill_between(range(periods+1),
                               irf_values - 1.96*se,
                               irf_values + 1.96*se,
                               alpha=0.2, color='blue')

            ax.set_title(f'Response of {response_var} to {shock_var} shock')
            ax.set_xlabel('Periods (15-min intervals)')
            ax.set_ylabel('Response')
            ax.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    print(f"\nImpulse response plot saved to: {output_file}")
    plt.close()


def plot_cross_market_irf(var_result, periods=6, output_file='cross_market_irf.png'):
    """
    Plot cross-market IRFs (as in Figure 6 of the paper).
    Shows: Polymarket -> Kalshi and Kalshi -> Polymarket
    """
    irf = var_result.irf(periods=periods)
    irf_data = irf.irfs
    stderr = irf.stderr()

    names = var_result.names
    poly_idx = names.index('R_Poly')
    kalshi_idx = names.index('R_Kalshi')

    fig, ax = plt.subplots(figsize=(10, 6))

    # Polymarket shock -> Kalshi response (red in paper)
    poly_to_kalshi = irf_data[:, kalshi_idx, poly_idx]
    ax.plot(range(periods+1), poly_to_kalshi, 'r-', linewidth=2,
            label='Polymarket → Kalshi')
    if stderr is not None:
        se = stderr[:, kalshi_idx, poly_idx]
        ax.fill_between(range(periods+1),
                       poly_to_kalshi - 1.96*se,
                       poly_to_kalshi + 1.96*se,
                       alpha=0.2, color='red')

    # Kalshi shock -> Polymarket response (blue in paper)
    kalshi_to_poly = irf_data[:, poly_idx, kalshi_idx]
    ax.plot(range(periods+1), kalshi_to_poly, 'b-', linewidth=2,
            label='Kalshi → Polymarket')
    if stderr is not None:
        se = stderr[:, poly_idx, kalshi_idx]
        ax.fill_between(range(periods+1),
                       kalshi_to_poly - 1.96*se,
                       kalshi_to_poly + 1.96*se,
                       alpha=0.2, color='blue')

    ax.axhline(y=0, color='k', linestyle='--', alpha=0.5)
    ax.set_xlabel('Horizon (15-min periods)')
    ax.set_ylabel('Response (%)')
    ax.set_title('Cross-Market Impulse Response Functions\n(Mamdani NYC Mayor Market)')
    ax.legend()
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    print(f"Cross-market IRF plot saved to: {output_file}")
    plt.close()


def interpret_results(var_result):
    """Provide interpretation of VAR results."""
    print("\n" + "="*60)
    print("INTERPRETATION")
    print("="*60)

    # Get coefficients
    coefs = var_result.params
    pvalues = var_result.pvalues

    # Polymarket equation
    print("\n--- Kalshi Return Equation ---")
    print("(What predicts Kalshi returns?)")

    kalshi_eq = var_result.params['R_Kalshi']
    kalshi_pv = var_result.pvalues['R_Kalshi']

    for var_name in kalshi_eq.index:
        coef = kalshi_eq[var_name]
        pv = kalshi_pv[var_name]
        sig = "***" if pv < 0.01 else "**" if pv < 0.05 else "*" if pv < 0.1 else ""
        print(f"  {var_name}: {coef:.4f} (p={pv:.4f}) {sig}")

    print("\n--- Polymarket Return Equation ---")
    print("(What predicts Polymarket returns?)")

    poly_eq = var_result.params['R_Poly']
    poly_pv = var_result.pvalues['R_Poly']

    for var_name in poly_eq.index:
        coef = poly_eq[var_name]
        pv = poly_pv[var_name]
        sig = "***" if pv < 0.01 else "**" if pv < 0.05 else "*" if pv < 0.1 else ""
        print(f"  {var_name}: {coef:.4f} (p={pv:.4f}) {sig}")

    # Key interpretation
    print("\n--- Key Finding ---")

    # Check if lagged Poly predicts Kalshi
    poly_to_kalshi_coef = kalshi_eq.get('L1.R_Poly', 0)
    poly_to_kalshi_pv = kalshi_pv.get('L1.R_Poly', 1)

    # Check if lagged Kalshi predicts Poly
    kalshi_to_poly_coef = poly_eq.get('L1.R_Kalshi', 0)
    kalshi_to_poly_pv = poly_pv.get('L1.R_Kalshi', 1)

    if poly_to_kalshi_pv < 0.05 and kalshi_to_poly_pv >= 0.05:
        print("POLYMARKET LEADS KALSHI in price discovery")
        print(f"  A 1% return on Polymarket predicts a {poly_to_kalshi_coef:.2f}% return on Kalshi")
    elif kalshi_to_poly_pv < 0.05 and poly_to_kalshi_pv >= 0.05:
        print("KALSHI LEADS POLYMARKET in price discovery")
        print(f"  A 1% return on Kalshi predicts a {kalshi_to_poly_coef:.2f}% return on Polymarket")
    elif poly_to_kalshi_pv < 0.05 and kalshi_to_poly_pv < 0.05:
        print("BIDIRECTIONAL price discovery (both markets influence each other)")
    else:
        print("NO SIGNIFICANT lead-lag relationship detected")


def main():
    import os
    data_dir = os.path.dirname(os.path.abspath(__file__))

    # Try to load the July 29 - Aug 3 data
    filepath = os.path.join(data_dir, 'var_price_table_jul29_aug3_15min.csv')

    if not os.path.exists(filepath):
        print(f"Data file not found: {filepath}")
        print("Please run create_var_price_table.py first")
        return

    print("="*60)
    print("VAR PRICE DISCOVERY ANALYSIS")
    print("Polymarket vs Kalshi - Mamdani NYC Mayor Market")
    print("="*60)

    # Load data
    returns, raw_df = load_and_prepare_data(filepath)

    print(f"\nData loaded: {len(returns)} observations")
    print(f"Date range: {returns.index.min()} to {returns.index.max()}")
    print(f"\nReturn statistics:")
    print(returns.describe())

    # Stationarity tests
    print("\n" + "="*60)
    print("STATIONARITY TESTS (ADF)")
    print("="*60)

    poly_stationary = adf_test(returns['R_Poly'], 'Polymarket Returns')
    kalshi_stationary = adf_test(returns['R_Kalshi'], 'Kalshi Returns')

    if not (poly_stationary and kalshi_stationary):
        print("\nWARNING: One or more series may be non-stationary.")
        print("VAR results should be interpreted with caution.")

    # Estimate VAR
    var_result, optimal_lag = estimate_var(returns, maxlags=5)

    # Granger causality
    gc_results = granger_causality_test(returns, maxlag=max(1, optimal_lag))

    # Interpretation
    interpret_results(var_result)

    # Impulse response functions
    print("\n" + "="*60)
    print("IMPULSE RESPONSE FUNCTIONS")
    print("="*60)

    plot_impulse_response(var_result, periods=6,
                         output_file=os.path.join(data_dir, 'irf_all.png'))
    plot_cross_market_irf(var_result, periods=6,
                         output_file=os.path.join(data_dir, 'irf_cross_market.png'))

    # Durbin-Watson test for autocorrelation in residuals
    print("\n" + "="*60)
    print("RESIDUAL DIAGNOSTICS")
    print("="*60)

    for i, name in enumerate(var_result.names):
        dw = durbin_watson(var_result.resid.values[:, i])
        print(f"Durbin-Watson ({name}): {dw:.4f}")
        if dw < 1.5:
            print(f"  => Positive autocorrelation may be present")
        elif dw > 2.5:
            print(f"  => Negative autocorrelation may be present")
        else:
            print(f"  => No significant autocorrelation")

    print("\n" + "="*60)
    print("ANALYSIS COMPLETE")
    print("="*60)


if __name__ == "__main__":
    main()

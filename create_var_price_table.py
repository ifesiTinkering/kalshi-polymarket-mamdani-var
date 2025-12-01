#!/usr/bin/env python3
"""
Create VAR-ready price table for specific time windows.
Filters to trading hours when both Kalshi and Polymarket are active.

Time Window 1: June 19-27, 2025 (the big price dip from ~90c to ~73c)
"""

import json
import glob
import pandas as pd
import numpy as np
from datetime import datetime, timezone
import os

# Configuration
INTERVAL_MINUTES = 15
KALSHI_CLOSED_START_UTC = 7   # 3am ET = 7am UTC (during EDT)
KALSHI_CLOSED_END_UTC = 12    # 8am ET = 12pm UTC (during EDT)

def load_polymarket_trades(data_dir):
    """Load all Polymarket trades and return as list of dicts."""
    trades = []
    poly_files = sorted(glob.glob(os.path.join(data_dir, 'polymarket_mamdani_batch*.json')))
    print(f"Loading {len(poly_files)} Polymarket files...")

    for f in poly_files:
        with open(f) as file:
            data = json.load(file)
            for t in data.get('trades', []):
                trades.append({
                    'timestamp': t['timestamp'],
                    'datetime': datetime.utcfromtimestamp(t['timestamp']),
                    'price': t['price'],
                    'side': t['side'],
                    'volume': t['token_amount'],
                    'usdc_amount': t['usdc_amount']
                })

    print(f"Loaded {len(trades)} Polymarket trades")
    return trades


def load_kalshi_trades(data_dir):
    """Load all Kalshi trades and return as list of dicts."""
    trades = []
    kalshi_files = sorted(glob.glob(os.path.join(data_dir, 'kalshi_trades_batch*.json')))
    print(f"Loading {len(kalshi_files)} Kalshi files...")

    for f in kalshi_files:
        with open(f) as file:
            data = json.load(file)
            for t in data.get('trades', []):
                dt_str = t['created_time']
                try:
                    dt = datetime.fromisoformat(dt_str.replace('Z', '+00:00'))
                except:
                    dt = datetime.strptime(dt_str, "%Y-%m-%dT%H:%M:%S.%fZ").replace(tzinfo=timezone.utc)

                timestamp = dt.timestamp()

                trades.append({
                    'timestamp': timestamp,
                    'datetime': dt.replace(tzinfo=None),
                    'price': t['yes_price'] / 100.0,
                    'side': t['taker_side'].upper(),
                    'volume': t['count'],
                    'ticker': t['ticker']
                })

    print(f"Loaded {len(trades)} Kalshi trades")
    return trades


def create_var_price_table(poly_trades, kalshi_trades, interval_minutes,
                            start_dt, end_dt, exclude_kalshi_closed=True):
    """
    Create a VAR-ready price table.

    - Uses last trade price per interval
    - Optionally excludes Kalshi closed hours (3-8am ET)
    - Only keeps rows where BOTH platforms have actual trades (no forward-fill)
    - Calculates log returns for VAR analysis
    """
    interval_seconds = interval_minutes * 60
    start_timestamp = start_dt.timestamp()
    end_timestamp = end_dt.timestamp()

    # Create DataFrames
    poly_df = pd.DataFrame(poly_trades)
    kalshi_df = pd.DataFrame(kalshi_trades)

    # Filter to time window
    poly_df = poly_df[(poly_df['timestamp'] >= start_timestamp) &
                       (poly_df['timestamp'] <= end_timestamp)]
    kalshi_df = kalshi_df[(kalshi_df['timestamp'] >= start_timestamp) &
                          (kalshi_df['timestamp'] <= end_timestamp)]

    # Filter YES trades only for Polymarket
    poly_yes = poly_df[poly_df['side'] == 'YES'].copy()

    print(f"Polymarket YES trades in window: {len(poly_yes)}")
    print(f"Kalshi trades in window: {len(kalshi_df)}")

    # Assign each trade to a bin
    poly_yes['bin'] = ((poly_yes['timestamp'] - start_timestamp) // interval_seconds).astype(int)
    kalshi_df['bin'] = ((kalshi_df['timestamp'] - start_timestamp) // interval_seconds).astype(int)

    # Get last price in each bin
    poly_last = poly_yes.sort_values('timestamp').groupby('bin').last()[['price', 'timestamp', 'datetime']]
    poly_last.columns = ['polymarket_price', 'polymarket_timestamp', 'polymarket_datetime']

    kalshi_last = kalshi_df.sort_values('timestamp').groupby('bin').last()[['price', 'timestamp', 'datetime']]
    kalshi_last.columns = ['kalshi_price', 'kalshi_timestamp', 'kalshi_datetime']

    # Create time bins
    n_bins = int((end_timestamp - start_timestamp) // interval_seconds) + 1
    result = pd.DataFrame({'bin': range(n_bins)})
    result['interval_start'] = [datetime.utcfromtimestamp(start_timestamp + i * interval_seconds) for i in result['bin']]
    result['interval_end'] = [datetime.utcfromtimestamp(start_timestamp + (i + 1) * interval_seconds) for i in result['bin']]

    # Add hour for filtering
    result['hour_utc'] = result['interval_start'].apply(lambda x: x.hour)

    # Merge prices
    result = result.merge(poly_last, on='bin', how='left')
    result = result.merge(kalshi_last, on='bin', how='left')

    # Exclude Kalshi closed hours if requested
    if exclude_kalshi_closed:
        before_filter = len(result)
        result = result[~((result['hour_utc'] >= KALSHI_CLOSED_START_UTC) &
                          (result['hour_utc'] < KALSHI_CLOSED_END_UTC))]
        print(f"Excluded {before_filter - len(result)} intervals during Kalshi closed hours (7-12 UTC)")

    # Drop rows where either platform has no trade (no forward-filling for VAR)
    result_clean = result.dropna(subset=['polymarket_price', 'kalshi_price']).copy()
    print(f"Intervals with both platforms trading: {len(result_clean)}")

    # Calculate log returns (better for VAR than simple returns)
    result_clean['polymarket_log_return'] = np.log(result_clean['polymarket_price']).diff() * 100
    result_clean['kalshi_log_return'] = np.log(result_clean['kalshi_price']).diff() * 100

    # Also include simple returns
    result_clean['polymarket_return'] = result_clean['polymarket_price'].pct_change() * 100
    result_clean['kalshi_return'] = result_clean['kalshi_price'].pct_change() * 100

    # Price spread
    result_clean['price_spread'] = result_clean['polymarket_price'] - result_clean['kalshi_price']
    result_clean['price_spread_cents'] = result_clean['price_spread'] * 100

    # Reset index
    result_clean = result_clean.reset_index(drop=True)

    return result_clean


def main():
    data_dir = os.path.dirname(os.path.abspath(__file__))

    print("=" * 60)
    print("Creating VAR-ready price table")
    print("=" * 60)

    # Load all trades
    poly_trades = load_polymarket_trades(data_dir)
    kalshi_trades = load_kalshi_trades(data_dir)

    # Time Window: July 29 - August 3, 2025
    start_dt = datetime(2025, 7, 29, 0, 0, 0)
    end_dt = datetime(2025, 8, 3, 23, 59, 0)

    print(f"\nTime Window: {start_dt} to {end_dt}")
    print(f"Interval: {INTERVAL_MINUTES} minutes")
    print(f"Excluding Kalshi closed hours: {KALSHI_CLOSED_START_UTC}:00 - {KALSHI_CLOSED_END_UTC}:00 UTC")

    result = create_var_price_table(
        poly_trades,
        kalshi_trades,
        INTERVAL_MINUTES,
        start_dt,
        end_dt,
        exclude_kalshi_closed=True
    )

    # Save to CSV
    output_file = os.path.join(data_dir, 'var_price_table_jul29_aug3_15min.csv')
    result.to_csv(output_file, index=False)

    print(f"\n" + "=" * 60)
    print(f"Saved to: {output_file}")
    print("=" * 60)

    # Summary stats
    print(f"\n=== SUMMARY ===")
    print(f"Total intervals: {len(result)}")
    print(f"Date range: {result['interval_start'].min()} to {result['interval_start'].max()}")
    print(f"\nPolymarket price: {result['polymarket_price'].min():.4f} - {result['polymarket_price'].max():.4f}")
    print(f"Kalshi price: {result['kalshi_price'].min():.4f} - {result['kalshi_price'].max():.4f}")
    print(f"\nMean spread (Poly - Kalshi): {result['price_spread_cents'].mean():.2f} cents")
    print(f"Spread range: {result['price_spread_cents'].min():.2f} to {result['price_spread_cents'].max():.2f} cents")

    # Show first few rows
    print(f"\n=== FIRST 10 ROWS ===")
    print(result[['interval_start', 'polymarket_price', 'kalshi_price', 'polymarket_log_return', 'kalshi_log_return']].head(10).to_string())

    # Show VAR-ready columns
    print(f"\n=== VAR-READY COLUMNS ===")
    print("For VAR analysis, use these columns:")
    print("  - polymarket_log_return")
    print("  - kalshi_log_return")
    print(f"\nNon-null return observations: {result['polymarket_log_return'].notna().sum()}")


if __name__ == "__main__":
    main()

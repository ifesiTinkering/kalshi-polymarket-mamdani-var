#!/usr/bin/env python3
"""
Create price tables for Polymarket and Kalshi YES tokens at different time intervals.
Generates 6 CSV files for 5, 10, 15, 20, 25, 30 minute intervals.

NOTE: Tabulation starts from June 25, 2025 (post-Democratic primary).
Before this date, Kalshi market (KXMAYORNYCPARTY-25-D) was "Will a Democrat win?"
while Polymarket was "Will Mamdani specifically win?" - these are not comparable.
After the primary, both markets represent the same outcome.
"""

import json
import glob
import pandas as pd
from datetime import datetime, timezone
import os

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
                    'price': t['price'],  # Already in decimal (e.g., 0.89 = 89 cents)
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
                # Parse ISO timestamp
                dt_str = t['created_time']
                # Handle both formats: with and without microseconds
                try:
                    dt = datetime.fromisoformat(dt_str.replace('Z', '+00:00'))
                except:
                    dt = datetime.strptime(dt_str, "%Y-%m-%dT%H:%M:%S.%fZ").replace(tzinfo=timezone.utc)

                timestamp = dt.timestamp()

                trades.append({
                    'timestamp': timestamp,
                    'datetime': dt.replace(tzinfo=None),  # Remove tz for consistency
                    'price': t['yes_price'] / 100.0,  # Convert cents to decimal
                    'side': t['taker_side'].upper(),
                    'volume': t['count'],
                    'ticker': t['ticker']
                })

    print(f"Loaded {len(trades)} Kalshi trades")
    return trades


def create_price_table(poly_trades, kalshi_trades, interval_minutes, start_timestamp, end_timestamp):
    """
    Create a price table at the specified interval.
    Uses the LAST trade price in each interval for each platform.
    """
    interval_seconds = interval_minutes * 60

    # Create time bins
    bins = []
    current = start_timestamp
    while current <= end_timestamp:
        bins.append(current)
        current += interval_seconds

    # Create DataFrames
    poly_df = pd.DataFrame(poly_trades)
    kalshi_df = pd.DataFrame(kalshi_trades)

    # Filter YES trades only for Polymarket
    poly_yes = poly_df[poly_df['side'] == 'YES'].copy()

    # Assign each trade to a bin
    poly_yes['bin'] = ((poly_yes['timestamp'] - start_timestamp) // interval_seconds).astype(int)
    kalshi_df['bin'] = ((kalshi_df['timestamp'] - start_timestamp) // interval_seconds).astype(int)

    # Get last price in each bin
    poly_last = poly_yes.sort_values('timestamp').groupby('bin').last()[['price', 'timestamp', 'datetime']]
    poly_last.columns = ['polymarket_price', 'polymarket_timestamp', 'polymarket_datetime']

    kalshi_last = kalshi_df.sort_values('timestamp').groupby('bin').last()[['price', 'timestamp', 'datetime']]
    kalshi_last.columns = ['kalshi_price', 'kalshi_timestamp', 'kalshi_datetime']

    # Merge on bin
    result = pd.DataFrame({'bin': range(len(bins) - 1)})
    result['interval_start'] = [datetime.utcfromtimestamp(start_timestamp + i * interval_seconds) for i in result['bin']]
    result['interval_end'] = [datetime.utcfromtimestamp(start_timestamp + (i + 1) * interval_seconds) for i in result['bin']]

    result = result.merge(poly_last, on='bin', how='left')
    result = result.merge(kalshi_last, on='bin', how='left')

    # Forward fill prices (carry last known price)
    result['polymarket_price_ffill'] = result['polymarket_price'].ffill()
    result['kalshi_price_ffill'] = result['kalshi_price'].ffill()

    # Calculate price difference
    result['price_diff'] = result['polymarket_price_ffill'] - result['kalshi_price_ffill']
    result['price_diff_cents'] = result['price_diff'] * 100

    # Calculate returns (log returns)
    result['polymarket_return'] = result['polymarket_price_ffill'].apply(lambda x: x if pd.isna(x) else x).pct_change() * 100
    result['kalshi_return'] = result['kalshi_price_ffill'].apply(lambda x: x if pd.isna(x) else x).pct_change() * 100

    return result


def main():
    data_dir = os.path.dirname(os.path.abspath(__file__))

    print("=" * 60)
    print("Loading trade data...")
    print("=" * 60)

    # Load all trades
    poly_trades = load_polymarket_trades(data_dir)
    kalshi_trades = load_kalshi_trades(data_dir)

    # Use June 25, 2025 as start date (post-Democratic primary)
    # Before this, the markets are not comparable (Democrat win vs Mamdani win)
    start_timestamp = datetime(2025, 6, 25, 0, 0, 0).timestamp()
    last_poly_timestamp = max(t['timestamp'] for t in poly_trades)

    print(f"\nAnalysis start (post-primary): {datetime.utcfromtimestamp(start_timestamp)}")
    print(f"Last Polymarket trade: {datetime.utcfromtimestamp(last_poly_timestamp)}")

    # Filter trades to only those after the primary
    poly_trades_filtered = [t for t in poly_trades if t['timestamp'] >= start_timestamp]
    kalshi_trades_filtered = [t for t in kalshi_trades if t['timestamp'] >= start_timestamp]
    print(f"Polymarket trades after primary: {len(poly_trades_filtered)}")
    print(f"Kalshi trades after primary: {len(kalshi_trades_filtered)}")

    # Time intervals to generate (in minutes)
    intervals = [5, 10, 15, 20, 25, 30]

    print("\n" + "=" * 60)
    print("Generating price tables...")
    print("=" * 60)

    for interval in intervals:
        print(f"\nCreating {interval}-minute interval table...")

        result = create_price_table(
            poly_trades_filtered,
            kalshi_trades_filtered,
            interval,
            start_timestamp,
            last_poly_timestamp
        )

        # Save to CSV
        output_file = os.path.join(data_dir, f'price_table_{interval}min.csv')
        result.to_csv(output_file, index=False)

        # Print summary
        valid_rows = result.dropna(subset=['polymarket_price', 'kalshi_price'])
        print(f"  Total intervals: {len(result)}")
        print(f"  Intervals with both prices: {len(valid_rows)}")
        print(f"  Saved to: {output_file}")

    print("\n" + "=" * 60)
    print("Done! Generated 6 CSV files.")
    print("=" * 60)


if __name__ == "__main__":
    main()

import json
import glob
from datetime import datetime, timezone
import plotly.graph_objects as go
import pandas as pd
import re

def parse_timestamp(timestamp_str):
    """Parse timestamp with varying microsecond precision."""
    timestamp_str = timestamp_str.replace('Z', '+00:00')

    # Normalize microseconds to 6 digits
    pattern = r'(\d{2}:\d{2}:\d{2})\.(\d+)([\+\-]\d{2}:\d{2})'
    match = re.search(pattern, timestamp_str)

    if match:
        seconds_part = match.group(1)
        microseconds = match.group(2)
        timezone_part = match.group(3)

        # Pad or truncate microseconds to exactly 6 digits
        microseconds = microseconds.ljust(6, '0')[:6]

        # Reconstruct the timestamp
        timestamp_str = timestamp_str[:match.start()] + f"{seconds_part}.{microseconds}{timezone_part}"

    return datetime.fromisoformat(timestamp_str)

print("Loading Kalshi Mamdani trade data...")

# Find all Kalshi batch files
batch_files = sorted(glob.glob('kalshi_trades_batch*.json'))
print(f"Found {len(batch_files)} batch files")

# Polymarket start date (from earlier analysis)
polymarket_start = datetime(2025, 4, 22, 14, 34, 55, tzinfo=timezone.utc)
print(f"\nFiltering trades from {polymarket_start} onwards...")

# Collect all trades
all_trades = []

for i, batch_file in enumerate(batch_files, 1):
    if i % 10 == 0:
        print(f"Processing batch {i}/{len(batch_files)}...")

    with open(batch_file, 'r') as f:
        data = json.load(f)

        for trade in data['trades']:
            # Parse the timestamp
            trade_time = parse_timestamp(trade['created_time'])

            # Only include trades from Polymarket start date onwards
            if trade_time >= polymarket_start:
                # Kalshi prices are already in decimal (0.01 to 0.99)
                # YES price is in the 'yes_price' field
                price = trade['yes_price'] / 100  # Convert cents to dollars

                all_trades.append({
                    'timestamp': trade_time.timestamp(),
                    'datetime': trade_time,
                    'price': price,
                    'count': trade['count'],
                    'taker_side': trade['taker_side']
                })

print(f"\nTotal trades in date range: {len(all_trades)}")

if len(all_trades) == 0:
    print("No trades found in the specified date range!")
    print("Kalshi trades might not overlap with Polymarket dates.")
    exit(1)

# Convert to DataFrame and sort
df = pd.DataFrame(all_trades)
df = df.sort_values('timestamp')

print(f"Date range: {df['datetime'].min()} to {df['datetime'].max()}")
print(f"Price range: ${df['price'].min():.4f} to ${df['price'].max():.4f}")

# Sample for faster rendering (every 10th trade + large trades)
sample_rate = 10
df_sampled = df.iloc[::sample_rate].copy()
# Add large trades
large_trades = df[df['count'] > 100]
df_sampled = pd.concat([df_sampled, large_trades]).drop_duplicates().sort_values('timestamp')

print(f"Sampled to {len(df_sampled)} trades for visualization")

# Create interactive plot
fig = go.Figure()

# Scatter plot
fig.add_trace(go.Scattergl(
    x=df_sampled['datetime'],
    y=df_sampled['price'],
    mode='markers',
    name='Trade Price',
    marker=dict(
        size=4,
        color=df_sampled['count'],
        colorscale='Viridis',
        showscale=True,
        colorbar=dict(title="Trade Count"),
        opacity=0.7
    ),
    text=[f"Time: {t}<br>Price: ${p:.4f}<br>Count: {c}"
          for t, p, c in zip(df_sampled['datetime'], df_sampled['price'], df_sampled['count'])],
    hovertemplate='%{text}<extra></extra>'
))

# Moving average (using full dataset for accuracy)
df['ma_1000'] = df['price'].rolling(window=1000, min_periods=1).mean()
# Sample the MA too
ma_sampled = df[['datetime', 'ma_1000']].iloc[::sample_rate]

fig.add_trace(go.Scattergl(
    x=ma_sampled['datetime'],
    y=ma_sampled['ma_1000'],
    mode='lines',
    name='1000-Trade Moving Average',
    line=dict(color='red', width=2.5)
))

fig.update_layout(
    title={
        'text': 'Kalshi: Zohran Mamdani NYC Mayoral Election - YES Token Price',
        'x': 0.5,
        'xanchor': 'center',
        'font': {'size': 20}
    },
    xaxis_title='Date/Time',
    yaxis_title='YES Token Price ($)',
    hovermode='closest',
    width=1400,
    height=700,
    template='plotly_white',
    yaxis=dict(range=[0, 1])
)

# Save chart
output_file = 'kalshi_mamdani_price_chart.html'
fig.write_html(output_file)
print(f"\n✓ Chart saved to: {output_file}")

# Summary statistics
print("\n=== KALSHI PRICE STATISTICS ===")
print(f"Mean Price: ${df['price'].mean():.4f}")
print(f"Median Price: ${df['price'].median():.4f}")
print(f"Std Dev: ${df['price'].std():.4f}")
print(f"Min Price: ${df['price'].min():.4f}")
print(f"Max Price: ${df['price'].max():.4f}")
print(f"\nTotal trades: {len(df):,}")
print(f"Total contracts: {df['count'].sum():,}")

import os
size_mb = os.path.getsize(output_file) / (1024*1024)
print(f"\nFile size: {size_mb:.1f}MB")

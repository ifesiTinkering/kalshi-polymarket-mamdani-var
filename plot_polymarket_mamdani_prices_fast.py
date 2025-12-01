import json
import glob
from datetime import datetime
import plotly.graph_objects as go
import pandas as pd

print("Loading Polymarket Mamdani trade data (with smart sampling)...")

# Find all batch files
batch_files = sorted(glob.glob('polymarket_mamdani_batch*.json'))
print(f"Found {len(batch_files)} batch files")

# Collect trades with sampling
all_trades = []
sample_rate = 50  # Take every 50th trade to reduce from 588k to ~12k points

for i, batch_file in enumerate(batch_files, 1):
    if i % 50 == 0:
        print(f"Processing batch {i}/{len(batch_files)}...")

    with open(batch_file, 'r') as f:
        data = json.load(f)

        # Sample trades
        for j, trade in enumerate(data['trades']):
            # Keep every Nth trade, plus always keep large trades
            if j % sample_rate == 0 or trade['usdc_amount'] > 10000:
                if trade['side'] == 'YES':
                    price = trade['price']
                else:
                    price = 1 - trade['price']

                all_trades.append({
                    'timestamp': trade['timestamp'],
                    'datetime': datetime.fromtimestamp(trade['timestamp']),
                    'price': price,
                    'side': trade['side'],
                    'usdc_amount': trade['usdc_amount']
                })

print(f"\nSampled trades: {len(all_trades)} (down from 588k)")

# Convert to DataFrame
df = pd.DataFrame(all_trades)
df = df.sort_values('timestamp')

print(f"Date range: {df['datetime'].min()} to {df['datetime'].max()}")

# Create interactive plot
fig = go.Figure()

# Scatter plot
fig.add_trace(go.Scattergl(  # Scattergl is faster for large datasets
    x=df['datetime'],
    y=df['price'],
    mode='markers',
    name='Trade Price',
    marker=dict(
        size=4,
        color=df['usdc_amount'],
        colorscale='Viridis',
        showscale=True,
        colorbar=dict(title="Trade Size (USDC)"),
        opacity=0.7
    ),
    text=[f"Time: {t}<br>Price: ${p:.4f}<br>Size: ${v:.2f}"
          for t, p, v in zip(df['datetime'], df['price'], df['usdc_amount'])],
    hovertemplate='%{text}<extra></extra>'
))

# Moving average
df['ma_500'] = df['price'].rolling(window=500, min_periods=1).mean()
fig.add_trace(go.Scattergl(
    x=df['datetime'],
    y=df['ma_500'],
    mode='lines',
    name='500-Trade Moving Average',
    line=dict(color='red', width=2.5)
))

fig.update_layout(
    title={
        'text': 'Polymarket: Zohran Mamdani NYC Mayor - YES Token Price (Sampled)',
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

# Save lightweight version
output_file = 'polymarket_mamdani_price_chart_fast.html'
fig.write_html(output_file)
print(f"\n✓ Fast-loading chart saved to: {output_file}")

# Check file size
import os
size_mb = os.path.getsize(output_file) / (1024*1024)
print(f"  File size: {size_mb:.1f}MB (vs 122MB before)")
print(f"\nOpen this file in your browser - it will load instantly!")

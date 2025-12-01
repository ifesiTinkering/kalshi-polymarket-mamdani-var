import json
import glob
from datetime import datetime
import plotly.graph_objects as go
import pandas as pd

print("Loading Polymarket Mamdani trade data...")

# Find all batch files
batch_files = sorted(glob.glob('polymarket_mamdani_batch*.json'))
print(f"Found {len(batch_files)} batch files")

# Collect all YES trades
all_trades = []

for i, batch_file in enumerate(batch_files, 1):
    if i % 50 == 0:
        print(f"Processing batch {i}/{len(batch_files)}...")

    with open(batch_file, 'r') as f:
        data = json.load(f)

        # Extract trades with YES side
        for trade in data['trades']:
            # We'll collect all trades (both YES and NO) to show the full picture
            # Price for NO tokens = 1 - price for YES
            if trade['side'] == 'YES':
                price = trade['price']
            else:
                # For NO trades, convert to YES equivalent price
                price = 1 - trade['price']

            all_trades.append({
                'timestamp': trade['timestamp'],
                'datetime': datetime.fromtimestamp(trade['timestamp']),
                'price': price,
                'side': trade['side'],
                'usdc_amount': trade['usdc_amount']
            })

print(f"\nTotal trades collected: {len(all_trades)}")

# Convert to DataFrame and sort by timestamp
df = pd.DataFrame(all_trades)
df = df.sort_values('timestamp')

print(f"Date range: {df['datetime'].min()} to {df['datetime'].max()}")
print(f"Price range: {df['price'].min():.4f} to {df['price'].max():.4f}")

# Create interactive plot with Plotly
fig = go.Figure()

# Add scatter plot for all trades
fig.add_trace(go.Scatter(
    x=df['datetime'],
    y=df['price'],
    mode='markers',
    name='Trade Price',
    marker=dict(
        size=3,
        color=df['usdc_amount'],
        colorscale='Viridis',
        showscale=True,
        colorbar=dict(title="Trade Size (USDC)"),
        opacity=0.6
    ),
    text=[f"Time: {t}<br>Price: ${p:.4f}<br>Side: {s}<br>Volume: ${v:.2f}"
          for t, p, s, v in zip(df['datetime'], df['price'], df['side'], df['usdc_amount'])],
    hovertemplate='%{text}<extra></extra>'
))

# Add moving average (1000-trade window for smoothing)
df['ma_1000'] = df['price'].rolling(window=1000, min_periods=1).mean()
fig.add_trace(go.Scatter(
    x=df['datetime'],
    y=df['ma_1000'],
    mode='lines',
    name='1000-Trade Moving Average',
    line=dict(color='red', width=2),
    hovertemplate='Time: %{x}<br>MA Price: $%{y:.4f}<extra></extra>'
))

# Update layout
fig.update_layout(
    title={
        'text': 'Polymarket: Zohran Mamdani NYC Mayoral Election - YES Token Price',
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
    showlegend=True,
    legend=dict(
        yanchor="top",
        y=0.99,
        xanchor="left",
        x=0.01
    ),
    yaxis=dict(
        tickformat='.4f',
        range=[0, 1]
    )
)

# Save to HTML file
output_file = 'polymarket_mamdani_price_chart.html'
fig.write_html(output_file)
print(f"\n✓ Interactive chart saved to: {output_file}")
print(f"  Open this file in your browser to explore the data!")

# Also create a static version with matplotlib for quick viewing
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

print("\nCreating static chart...")

fig, ax = plt.subplots(figsize=(16, 8))

# Plot trades as scatter
scatter = ax.scatter(df['datetime'], df['price'],
                    c=df['usdc_amount'],
                    cmap='viridis',
                    alpha=0.5,
                    s=5,
                    label='Trades')

# Plot moving average
ax.plot(df['datetime'], df['ma_1000'],
        color='red',
        linewidth=2,
        label='1000-Trade Moving Average',
        alpha=0.8)

# Format x-axis
ax.xaxis.set_major_formatter(mdates.DateFormatter('%m/%d %H:%M'))
ax.xaxis.set_major_locator(mdates.AutoDateLocator())
plt.xticks(rotation=45, ha='right')

# Labels and title
ax.set_xlabel('Date/Time', fontsize=12)
ax.set_ylabel('YES Token Price ($)', fontsize=12)
ax.set_title('Polymarket: Zohran Mamdani NYC Mayoral Election - YES Token Price\nAll Trades with 1000-Trade Moving Average',
             fontsize=14, fontweight='bold')
ax.set_ylim([0, 1])
ax.grid(True, alpha=0.3)
ax.legend(loc='upper left')

# Add colorbar
cbar = plt.colorbar(scatter, ax=ax)
cbar.set_label('Trade Size (USDC)', fontsize=10)

plt.tight_layout()

# Save static chart
static_file = 'polymarket_mamdani_price_chart.png'
plt.savefig(static_file, dpi=300, bbox_inches='tight')
print(f"✓ Static chart saved to: {static_file}")

# Show summary statistics
print("\n=== PRICE STATISTICS ===")
print(f"Mean Price: ${df['price'].mean():.4f}")
print(f"Median Price: ${df['price'].median():.4f}")
print(f"Std Dev: ${df['price'].std():.4f}")
print(f"Min Price: ${df['price'].min():.4f}")
print(f"Max Price: ${df['price'].max():.4f}")

print("\n=== VOLUME STATISTICS ===")
print(f"Total Volume: ${df['usdc_amount'].sum():,.2f}")
print(f"Average Trade Size: ${df['usdc_amount'].mean():.2f}")
print(f"Median Trade Size: ${df['usdc_amount'].median():.2f}")
print(f"Largest Trade: ${df['usdc_amount'].max():.2f}")

print("\nDone! Open the HTML file for interactive exploration.")

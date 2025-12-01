"""
Create aligned price charts for Polymarket and Kalshi with identical x-axis ranges.
"""

import json
import glob
from datetime import datetime, timezone
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np

# Common date range (when both markets have data)
START_DATE = datetime(2025, 4, 22)
END_DATE = datetime(2025, 11, 7)

# Chart dimensions (same for both)
FIG_WIDTH = 16
FIG_HEIGHT = 8
DPI = 200

def load_polymarket_trades():
    """Load Polymarket trades."""
    trades = []
    for f in sorted(glob.glob('/Users/ifesionubogu/Desktop/PRICE_DISCOVERY_KALSHI_POLY/KALSHI_MAMDANI_TRADES/polymarket_mamdani_batch*.json')):
        with open(f) as file:
            data = json.load(file)
            for t in data.get('trades', []):
                dt = datetime.utcfromtimestamp(t['timestamp'])
                if START_DATE <= dt <= END_DATE and t['side'] == 'YES':
                    trades.append({
                        'datetime': dt,
                        'price': t['price'],
                        'volume': t['token_amount']
                    })
    return pd.DataFrame(trades).sort_values('datetime')

def load_kalshi_trades():
    """Load Kalshi trades."""
    trades = []
    for f in sorted(glob.glob('/Users/ifesionubogu/Desktop/PRICE_DISCOVERY_KALSHI_POLY/KALSHI_MAMDANI_TRADES/kalshi_trades_batch*.json')):
        with open(f) as file:
            data = json.load(file)
            for t in data.get('trades', []):
                dt_str = t['created_time']
                try:
                    dt = datetime.fromisoformat(dt_str.replace('Z', '+00:00')).replace(tzinfo=None)
                except:
                    dt = datetime.strptime(dt_str, "%Y-%m-%dT%H:%M:%S.%fZ")

                if START_DATE <= dt <= END_DATE:
                    trades.append({
                        'datetime': dt,
                        'price': t['yes_price'] / 100.0,
                        'volume': t['count']
                    })
    return pd.DataFrame(trades).sort_values('datetime')

def create_chart(df, title, output_file, color='blue'):
    """Create a price chart with consistent formatting."""
    fig, ax = plt.subplots(figsize=(FIG_WIDTH, FIG_HEIGHT), dpi=DPI)

    # Show more data points (every 5th point instead of heavy sampling)
    sample_rate = max(1, len(df) // 50000)
    df_plot = df.iloc[::sample_rate].copy()

    # Plot scatter points
    scatter = ax.scatter(
        df_plot['datetime'],
        df_plot['price'],
        s=3,
        alpha=0.5,
        c=color,
        label='Trade Price'
    )

    # Calculate and plot moving average (time-based: 6 hours)
    df['ma'] = df.set_index('datetime')['price'].rolling('6H').mean().values
    ma_sample = df.iloc[::sample_rate]
    ax.plot(ma_sample['datetime'], ma_sample['ma'], 'r-', linewidth=1.5, label='6-Hour Moving Average')

    # Set consistent x-axis limits
    ax.set_xlim(START_DATE, END_DATE)
    ax.set_ylim(0, 1.0)

    # Format x-axis with monthly ticks
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
    ax.xaxis.set_minor_locator(mdates.WeekdayLocator(byweekday=mdates.MO))

    # Grid - only major monthly lines, darker for visibility
    ax.grid(True, alpha=0.7, which='major', linewidth=1.2, color='black')

    # Labels
    ax.set_xlabel('Date', fontsize=12)
    ax.set_ylabel('YES Token Price ($)', fontsize=12)
    ax.set_title(title, fontsize=14, fontweight='bold')
    ax.legend(loc='lower right')

    # Rotate x labels
    plt.xticks(rotation=45, ha='right')

    plt.tight_layout()
    plt.savefig(output_file, dpi=DPI, bbox_inches='tight', facecolor='white')
    plt.close()
    print(f"Saved: {output_file}")

# Load data
print("Loading Polymarket trades...")
poly_df = load_polymarket_trades()
print(f"  Loaded {len(poly_df)} YES trades")

print("Loading Kalshi trades...")
kalshi_df = load_kalshi_trades()
print(f"  Loaded {len(kalshi_df)} trades")

# Create aligned charts
output_dir = '/Users/ifesionubogu/Desktop/PRICE_DISCOVERY_KALSHI_POLY/KALSHI_MAMDANI_TRADES'

print("\nCreating aligned charts...")
create_chart(
    poly_df,
    'Polymarket: Zohran Mamdani NYC Mayoral Election - YES Token Price',
    f'{output_dir}/polymarket_aligned.png',
    color='purple'
)

create_chart(
    kalshi_df,
    'Kalshi: Zohran Mamdani NYC Mayoral Election - YES Token Price',
    f'{output_dir}/kalshi_aligned.png',
    color='blue'
)

print("\nDone! Both charts now have:")
print(f"  - Same date range: {START_DATE.strftime('%b %d, %Y')} to {END_DATE.strftime('%b %d, %Y')}")
print(f"  - Same dimensions: {FIG_WIDTH}x{FIG_HEIGHT} inches at {DPI} DPI")
print(f"  - Same y-axis: 0 to 1.0")
print(f"  - Aligned month labels")

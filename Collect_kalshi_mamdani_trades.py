import requests
import json
from datetime import datetime
import re

def parse_timestamp(timestamp_str):
    """Parse timestamp with varying microsecond precision."""
    # Replace 'Z' with '+00:00' for UTC
    timestamp_str = timestamp_str.replace('Z', '+00:00')

    # Normalize microseconds to 6 digits
    # Pattern: finds the seconds.microseconds part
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

url = "https://api.elections.kalshi.com/trade-api/v2/markets/trades"

cursor = None
batch_number = 1
total_trades_collected = 0

while True:
    # Build query parameters
    querystring = {"limit": "1000", "ticker": "KXMAYORNYCPARTY-25-D"}
    if cursor:
        querystring["cursor"] = cursor

    print(f"\nFetching batch {batch_number}...")
    response = requests.get(url, params=querystring)
    data = response.json()

    # Check if we got trades
    if data.get('trades') and len(data['trades']) > 0:
        trades = data['trades']
        total_trades_collected += len(trades)

        # Trades are typically in descending order (newest first)
        start_time = parse_timestamp(trades[-1]['created_time'])
        end_time = parse_timestamp(trades[0]['created_time'])

        # Format filename
        start_str = start_time.strftime('%Y%m%d_%H%M%S')
        end_str = end_time.strftime('%Y%m%d_%H%M%S')
        filename = f"kalshi_trades_batch{batch_number:03d}_{start_str}_to_{end_str}.json"

        # Write to file
        with open(filename, 'w') as f:
            json.dump(data, f, indent=2)

        print(f"✓ Data written to {filename}")
        print(f"  Trades in this batch: {len(trades)}")
        print(f"  Time range: {start_time} to {end_time}")
        print(f"  Total trades collected so far: {total_trades_collected}")

        # Check if there's a cursor for the next page
        if 'cursor' in data and data['cursor']:
            cursor = data['cursor']
            print(f"  Next cursor: {cursor}")
            batch_number += 1
        else:
            print("\n✓ No more pages. All trades collected!")
            break
    else:
        print("No trades found in response")
        break

print(f"\n=== COMPLETE ===")
print(f"Total batches: {batch_number}")
print(f"Total trades: {total_trades_collected}")
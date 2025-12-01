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

# Polymarket CLOB API base URL
url = "https://clob.polymarket.com/data/trades"

# Mamdani market condition ID
condition_id = "0xebddfcf7b4401dade8b4031770a1ab942b01854f3bed453d5df9425cd9f211a9"

batch_number = 1
total_trades_collected = 0
last_trade_id = None

print("Fetching Polymarket trades for Zohran Mamdani NYC Mayoral Election market...")
print(f"Condition ID: {condition_id}\n")

while True:
    # Build query parameters
    querystring = {"market": condition_id}

    # Use 'before' parameter for pagination if we have a last trade ID
    if last_trade_id:
        querystring["before"] = last_trade_id

    print(f"\nFetching batch {batch_number}...")
    response = requests.get(url, params=querystring)

    if response.status_code != 200:
        print(f"Error: HTTP {response.status_code}")
        print(f"Response: {response.text}")
        break

    data = response.json()

    # Check if we got trades
    if isinstance(data, list) and len(data) > 0:
        trades = data
        total_trades_collected += len(trades)

        # Trades are typically in descending order (newest first)
        # Get the match_time from first and last trade
        start_time = parse_timestamp(trades[-1]['match_time'])
        end_time = parse_timestamp(trades[0]['match_time'])

        # Format filename
        start_str = start_time.strftime('%Y%m%d_%H%M%S')
        end_str = end_time.strftime('%Y%m%d_%H%M%S')
        filename = f"polymarket_mamdani_batch{batch_number:03d}_{start_str}_to_{end_str}.json"

        # Write to file
        with open(filename, 'w') as f:
            json.dump(data, f, indent=2)

        print(f"✓ Data written to {filename}")
        print(f"  Trades in this batch: {len(trades)}")
        print(f"  Time range: {start_time} to {end_time}")
        print(f"  Total trades collected so far: {total_trades_collected}")

        # Store the last trade ID for pagination
        last_trade_id = trades[-1]['id']
        print(f"  Last trade ID: {last_trade_id}")

        batch_number += 1

        # If we got fewer trades than expected, we might be at the end
        if len(trades) < 100:  # Assuming API returns up to 100 per page
            print("\n✓ Received fewer trades than expected. Likely at the end.")
            break
    else:
        print("✓ No more trades found. All trades collected!")
        break

print(f"\n=== COMPLETE ===")
print(f"Total batches: {batch_number - 1}")
print(f"Total trades: {total_trades_collected}")

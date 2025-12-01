import requests
import json
from datetime import datetime

# GraphQL endpoint
url = "https://api.goldsky.com/api/public/project_cl6mb8i9h0003e201j6li0diw/subgraphs/orderbook-subgraph/prod/gn"

# Mamdani market token IDs
yes_token_id = "33945469250963963541781051637999677727672635213493648594066577298999471399137"
no_token_id = "105832362350788616148612362642992403996714020918558917275151746177525518770551"

batch_number = 1
total_trades_collected = 0
skip = 0
batch_size = 1000  # Max items per query

print("Fetching Polymarket trades for Zohran Mamdani NYC Mayoral Election market...")
print(f"YES Token ID: {yes_token_id}")
print(f"NO Token ID: {no_token_id}\n")

while True:
    # GraphQL query to get order filled events for Mamdani market
    query = """
    {
      orderFilledEvents(
        first: %d
        skip: %d
        orderBy: timestamp
        orderDirection: desc
        where: {
          or: [
            {makerAssetId: "%s"},
            {makerAssetId: "%s"},
            {takerAssetId: "%s"},
            {takerAssetId: "%s"}
          ]
        }
      ) {
        id
        timestamp
        maker
        taker
        makerAssetId
        takerAssetId
        makerAmountFilled
        takerAmountFilled
        transactionHash
      }
    }
    """ % (batch_size, skip, yes_token_id, no_token_id, yes_token_id, no_token_id)

    print(f"\nFetching batch {batch_number} (skip={skip})...")
    response = requests.post(url, json={'query': query})

    if response.status_code != 200:
        print(f"Error: HTTP {response.status_code}")
        print(f"Response: {response.text}")
        break

    data = response.json()

    # Check for errors
    if 'errors' in data:
        print(f"GraphQL Error: {data['errors']}")
        break

    # Get trades
    trades = data.get('data', {}).get('orderFilledEvents', [])

    if len(trades) == 0:
        print("✓ No more trades found. All trades collected!")
        break

    total_trades_collected += len(trades)

    # Trades are in descending order (newest first)
    # Get timestamps
    start_time = datetime.fromtimestamp(int(trades[-1]['timestamp']))
    end_time = datetime.fromtimestamp(int(trades[0]['timestamp']))

    # Format filename
    start_str = start_time.strftime('%Y%m%d_%H%M%S')
    end_str = end_time.strftime('%Y%m%d_%H%M%S')
    filename = f"polymarket_mamdani_batch{batch_number:03d}_{start_str}_to_{end_str}.json"

    # Convert trades to more readable format
    readable_trades = []
    for trade in trades:
        # Determine price from the trade
        # When makerAssetId is 0, maker is paying USDC, so taker is selling tokens
        # When takerAssetId is 0, taker is paying USDC, so maker is selling tokens

        if trade['makerAssetId'] == '0':
            # Maker paying USDC, taker selling tokens
            usdc_amount = int(trade['makerAmountFilled']) / 1e6
            token_amount = int(trade['takerAmountFilled']) / 1e6
            token_id = trade['takerAssetId']
        else:
            # Taker paying USDC, maker selling tokens
            usdc_amount = int(trade['takerAmountFilled']) / 1e6
            token_amount = int(trade['makerAmountFilled']) / 1e6
            token_id = trade['makerAssetId']

        price = usdc_amount / token_amount if token_amount > 0 else 0
        side = "YES" if token_id == yes_token_id else "NO"

        readable_trade = {
            'id': trade['id'],
            'timestamp': int(trade['timestamp']),
            'datetime': datetime.fromtimestamp(int(trade['timestamp'])).isoformat(),
            'maker': trade['maker'],
            'taker': trade['taker'],
            'side': side,
            'token_amount': token_amount,
            'usdc_amount': usdc_amount,
            'price': round(price, 4),
            'transaction_hash': trade['transactionHash'],
            'raw': trade
        }
        readable_trades.append(readable_trade)

    # Write to file
    with open(filename, 'w') as f:
        json.dump({
            'batch': batch_number,
            'count': len(readable_trades),
            'trades': readable_trades
        }, f, indent=2)

    print(f"✓ Data written to {filename}")
    print(f"  Trades in this batch: {len(trades)}")
    print(f"  Time range: {start_time} to {end_time}")
    print(f"  Total trades collected so far: {total_trades_collected}")

    # If we got fewer trades than batch_size, we're done
    if len(trades) < batch_size:
        print("\n✓ Received fewer trades than batch size. All trades collected!")
        break

    # Update for next batch
    skip += batch_size
    batch_number += 1

print(f"\n=== COMPLETE ===")
print(f"Total batches: {batch_number}")
print(f"Total trades: {total_trades_collected}")

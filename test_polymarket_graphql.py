import requests
import json

# GraphQL endpoint
url = "https://api.goldsky.com/api/public/project_cl6mb8i9h0003e201j6li0diw/subgraphs/orderbook-subgraph/prod/gn"

# Mamdani market token IDs
yes_token_id = "33945469250963963541781051637999677727672635213493648594066577298999471399137"
no_token_id = "105832362350788616148612362642992403996714020918558917275151746177525518770551"

# GraphQL query to get order filled events for Mamdani market
# We filter by token IDs (either maker or taker asset)
query = """
{
  orderFilledEvents(
    first: 10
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
""" % (yes_token_id, no_token_id, yes_token_id, no_token_id)

# Make the request
response = requests.post(url, json={'query': query})

print("Status Code:", response.status_code)
print("\nResponse:")
print(json.dumps(response.json(), indent=2))

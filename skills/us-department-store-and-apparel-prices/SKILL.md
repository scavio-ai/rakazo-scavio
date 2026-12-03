---
name: us-department-store-and-apparel-prices
description: "Product search, prices, sale prices, sizes, stock and reviews from Macy's, Kohl's, JCPenney, Nordstrom, Nordstrom Rack, Saks Fifth Avenue, Belk and Gap Inc. (Gap, Old Navy, Banana Republic, Athleta) as structured JSON through Scavio. Use when the user wants clothing or home goods prices, size availability or a comparison across these stores."
---

# US Department Store and Apparel Data

Scavio returns public pages as structured JSON through one API key. This skill covers the platforms in the table below. It says which reference to read, how every request is shaped, what a call costs, and what to do when one fails. The files under `references/` hold the endpoints, parameters, measured response shapes and the traps for each platform. Open the reference before the first call to a platform in a session, and call from the reference, not from memory.

## Platforms

Each row is one reference file. Endpoint counts and credits are per call unless the row says otherwise; the reference has the exact table.

| Platform | Reference | Endpoints | Credits per call |
|---|---|---|---|
| Macy's | [macys-product-data](references/macys-product-data.md) | 9 | 1 |
| Kohl's | [kohls-product-data](references/kohls-product-data.md) | 9 | 2; stores 1 |
| JCPenney | [jcpenney-product-data](references/jcpenney-product-data.md) | 11 | 1 |
| Nordstrom | [nordstrom-product-data](references/nordstrom-product-data.md) | 8 | 5; availability and reviews 10 |
| Nordstrom Rack | [nordstrom-rack-product-data](references/nordstrom-rack-product-data.md) | 8 | 5; availability and reviews 10 |
| Saks Fifth Avenue | [saks-fifth-avenue-api](references/saks-fifth-avenue-api.md) | 9 | 2 |
| Belk | [belk-api](references/belk-api.md) | 10 | 2; product and variant 2 or 4, store availability 1 plus 2 per variant looked up |
| Gap Inc. | [gap-old-navy-api](references/gap-old-navy-api.md) | 11 | 1 |

## Setup in Rakazo

Every call runs `curl` in your computer's shell and reads the key from the shell variable `$SCAVIO_API_KEY`. Save the key once as a command variable so it never enters the chat:

1. Call `request_secret` with this request. Rakazo shows the user a protected card; the value is encrypted and exported to your shell commands as `$SCAVIO_API_KEY` from the next command on. Calling it again with the same name returns the saved reference instead of asking twice.

```json
{
  "label": "Scavio API key",
  "purpose": "api_key",
  "credential": { "name": "scavio-api-key", "auth": { "type": "command" } }
}
```

2. If the user has no key yet, send them to [dashboard.scavio.dev/sign-up](https://dashboard.scavio.dev/sign-up?utm_source=rakazo&utm_medium=plugin&utm_campaign=us-department-store-and-apparel-prices) to create a free account (50 free credits, no card required); the key is on the dashboard. Then show the card.
3. Confirm the key works with the free usage call: `curl -s https://api.scavio.dev/api/v1/usage -H "Authorization: Bearer $SCAVIO_API_KEY"`.

The references also carry a generic Setup section (exporting the variable or signing in with `npx scavio login`). In Rakazo, skip it: the step above replaces it. Never print, echo or paste the key, never ask the user to type it into the chat, and keep `$SCAVIO_API_KEY` as a variable reference in every command.

## Request format

- Base URL `https://api.scavio.dev`. Most endpoints are `POST /api/v1/<platform>/<resource>`; the Google verticals built on the v2 engine are `POST /api/v2/...`. The reference gives the exact path, so copy it from there.
- Every request is a `POST` with a JSON body and the header `Authorization: Bearer $SCAVIO_API_KEY`.
- Every successful response is the envelope `{ data, response_time, credits_used, credits_remaining }`. A top-level `warnings` array appears only when the request carried a retired parameter.
- Unknown parameters are ignored, not rejected. A `200` does not prove a parameter was honoured; check the response against what was asked.
- Some endpoints take up to a few minutes on a slow page. Give `curl` a generous `--max-time` (180 seconds) rather than a short one.
- Responses can be large. Save them to a file and pick the fields you need with `jq` before you read them.

```bash
curl -s --max-time 180 -X POST https://api.scavio.dev/api/v2/google \
  -H "Authorization: Bearer $SCAVIO_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"query": "best mechanical keyboard"}' -o /tmp/scavio.json
jq '.credits_used, .credits_remaining' /tmp/scavio.json
```

## Cost gate

Costs in the references are per call; a loop over pages, ids or stores multiplies them.

- Prefer the cheapest endpoint that fully answers the question. Do not fetch extra pages, reviews or detail rows the user did not ask for.
- Before a job of more than a few calls, tell the user the unit cost, the number of calls and the total. If the user already asked for this exact request, the cost line is enough; ask before widening the paid scope.
- After the call, report `credits_used` and `credits_remaining` from the response, not the estimate.
- A `400`, `401`, `402` or `429` is never billed, and neither is a `502` or `503`. Some `404` answers are billed because the lookup did complete; each reference says which. Never retry in a tight loop.

## Failure handling

- `400` - an invalid or missing parameter. Re-read the reference and fix the body; nothing was billed.
- `401` - the key is missing or invalid. Run the Setup step again with `"replace": true` on the `request_secret` request.
- `402` - out of credits. The body carries `credit_balance`, a `message` and `billing_url`. Stop and give the user the balance and the link.
- `404` - the platform had nothing for that id. Normal on some endpoints and sometimes billed. Skip the item; do not retry it.
- `429` - too many requests in flight for the plan. Scavio limits concurrency, not requests per minute. Wait for a request to finish, then retry one at a time.
- `502` / `503` - the platform is temporarily unavailable. Wait a few seconds and retry slowly. Nothing was billed.
- If the response has no `data` key, branch on the status code, never on a field inside `data`.

## Workflow

1. Identify the platform and the resource the user wants.
2. Open that platform's reference and pick the cheapest endpoint that answers.
3. Make sure `$SCAVIO_API_KEY` is set (Setup above).
4. Call the endpoint exactly as the reference shows it, then report the answer with `credits_used` and `credits_remaining`.

For a multi-store comparison, open each reference, then run the calls one after another. For a platform not in the table, Scavio covers 200+ more at [scavio.dev/docs](https://scavio.dev/docs?utm_source=rakazo&utm_medium=plugin&utm_campaign=us-department-store-and-apparel-prices).

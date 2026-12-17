# PriceSentry Starter: read-only competitor price, stock-out and MAP monitoring API

Zero-dependency Python, JSON Schema and MCP config for the [PriceSentry](https://pricesentry.listingrail.com) monitoring API. PriceSentry checks public competitor product URLs and returns advertised price, currency, stock state, matched SKU or variant, and observation timestamps. It is strictly read-only: it never changes merchant prices or stock, and a failed fetch is never reported as sold out or as a price change.

- Live product and free 5-URL checker: https://pricesentry.listingrail.com
- Pricing and billing preview: https://pricesentry.listingrail.com/pricing
- MCP server setup: https://pricesentry.listingrail.com/mcp
- Sanitized OpenAPI 3.1 spec: https://pricesentry.listingrail.com/openapi.json
- Dated comparisons: https://pricesentry.listingrail.com/compare/prisync, https://pricesentry.listingrail.com/compare/pricemole, https://pricesentry.listingrail.com/compare/price2spy, https://pricesentry.listingrail.com/compare/pricefy, https://pricesentry.listingrail.com/compare/pricekit, https://pricesentry.listingrail.com/compare/priceotus

## Plans (checked 17 Dec 2026)

| Plan | Monthly | Annual (10x monthly, 2 months free) | Billable SKUs |
| --- | --- | --- | --- |
| Starter | $49/month | $490/year | 500 |
| Growth | $129/month | $1,290/year | 2,500 |
| Scale | $249/month | $2,490/year | 10,000 |

Every plan includes 4 checks per day, email/Slack/HMAC-signed webhook alerts, MAP price-floor flags for human review, and REST + MCP API access at $0 API surcharge. Every account starts with a 14-day no-card trial. The free checker handles up to 5 public product URLs with no account and no card.

## Quickstart (Python 3.9+, no pip install)

```bash
git clone https://github.com/benthepythondev00/pricesentry-starter.git
cd pricesentry-starter

# Live plan table from GET /api/plans (no key)
python3 pricesentry_client.py plans

# Free 5-URL checker (no key)
python3 pricesentry_client.py check https://example-store.myshopify.com/products/espresso-grinder?variant=401001

# Workspace API key from the PriceSentry workspace
export PRICESENTRY_API_KEY="YOUR_PRICESENTRY_API_KEY"
python3 pricesentry_client.py items
python3 pricesentry_client.py mcp-tools
python3 pricesentry_client.py mcp-call get_run_health
```

Replace `YOUR_PRICESENTRY_API_KEY` with the key shown in your PriceSentry workspace. Send it as `Authorization: Bearer <key>` or `X-API-Key: <key>` on REST calls.

## REST examples

```bash
curl -s https://pricesentry.listingrail.com/api/plans

curl -s -X POST https://pricesentry.listingrail.com/api/check \
  -H 'Content-Type: application/json' \
  -d '{"urls":["https://example-store.myshopify.com/products/espresso-grinder?variant=401001"]}'

curl -s https://pricesentry.listingrail.com/api/items \
  -H "Authorization: Bearer $PRICESENTRY_API_KEY"
```

## MCP server

The MCP endpoint is `https://pricesentry.listingrail.com/mcp/rpc` (JSON-RPC 2.0 over Streamable HTTP, Bearer API key). Tools: `check_urls`, `list_tracked_items`, `get_price_history`, `list_map_exceptions`, `get_run_health`.

Add [examples/mcp-client-config.json](examples/mcp-client-config.json) to Claude Desktop, Cursor, Windsurf, or another MCP client, or use:

```bash
claude mcp add --transport http pricesentry https://pricesentry.listingrail.com/mcp/rpc \
  --header "Authorization: Bearer YOUR_PRICESENTRY_API_KEY"
```

## Files

- `pricesentry_client.py` — stdlib-only CLI and importable client.
- `schema/observation.schema.json` — JSON Schema for one observation row returned by `/api/check`.
- `examples/sample-observations.json` — illustrative response shape (not a live sample).
- `examples/mcp-client-config.json` — MCP client configuration template.

## Tests

```bash
python3 -m py_compile pricesentry_client.py
python3 -u -c "import json; json.load(open('schema/observation.schema.json')); json.load(open('examples/sample-observations.json'))"
python3 pricesentry_client.py --json plans
```

## License

MIT. See [LICENSE](LICENSE).

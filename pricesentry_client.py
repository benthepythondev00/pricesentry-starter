#!/usr/bin/env python3
"""Zero-dependency PriceSentry starter client (Python 3.9+).

Uses only the Python standard library. Free calls need no API key:
  - GET  /api/plans
  - POST /api/check (up to 5 public product URLs)
Workspace calls read the API key from --api-key or PRICESENTRY_API_KEY:
  - GET  /api/items
  - POST /mcp/rpc (JSON-RPC MCP tools/list and tools/call)
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_BASE_URL = "https://pricesentry.listingrail.com"


class PriceSentryError(RuntimeError):
    pass


class PriceSentryClient:
    def __init__(self, base_url: str = DEFAULT_BASE_URL, api_key: str | None = None, timeout: float = 30.0):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key or os.environ.get("PRICESENTRY_API_KEY") or ""
        self.timeout = timeout

    def request(self, method: str, path: str, payload: dict | None = None, *, auth: bool = False) -> dict:
        headers = {"Accept": "application/json", "User-Agent": "pricesentry-starter/1.0"}
        data = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(payload).encode("utf-8")
        if auth:
            if not self.api_key:
                raise PriceSentryError("This command needs an API key: pass --api-key or set PRICESENTRY_API_KEY.")
            headers["Authorization"] = f"Bearer {self.api_key}"
        request = urllib.request.Request(f"{self.base_url}{path}", data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")
            raise PriceSentryError(f"HTTP {exc.code} for {method} {path}: {detail[:300]}") from exc
        except urllib.error.URLError as exc:
            raise PriceSentryError(f"Request to {self.base_url}{path} failed: {exc.reason}") from exc

    def plans(self) -> dict:
        return self.request("GET", "/api/plans")

    def check(self, urls: list[str]) -> dict:
        if not urls:
            raise PriceSentryError("Pass at least one public product URL.")
        if len(urls) > 5:
            raise PriceSentryError("The free checker accepts up to 5 URLs per call.")
        return self.request("POST", "/api/check", {"urls": urls})

    def items(self) -> dict:
        return self.request("GET", "/api/items", auth=True)

    def mcp(self, method: str, params: dict | None = None, request_id: int = 1) -> dict:
        body: dict = {"jsonrpc": "2.0", "id": request_id, "method": method}
        if params is not None:
            body["params"] = params
        return self.request("POST", "/mcp/rpc", body, auth=True)

    def mcp_tools(self) -> dict:
        return self.mcp("tools/list")

    def mcp_call(self, name: str, arguments: dict | None = None) -> dict:
        return self.mcp("tools/call", {"name": name, "arguments": arguments or {}})


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="PriceSentry zero-dependency starter client")
    parser.add_argument("--base-url", default=os.environ.get("PRICESENTRY_BASE_URL", DEFAULT_BASE_URL))
    parser.add_argument("--api-key", default="")
    parser.add_argument("--json", action="store_true", help="Print raw JSON")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("plans", help="Show live plans from GET /api/plans")
    check = sub.add_parser("check", help="Run the free 5-URL checker")
    check.add_argument("urls", nargs="+")
    sub.add_parser("items", help="List tracked items (needs an API key)")
    sub.add_parser("mcp-tools", help="List MCP tools (needs an API key)")
    call = sub.add_parser("mcp-call", help="Call one MCP tool (needs an API key)")
    call.add_argument("tool")
    call.add_argument("arguments", nargs="*", help="key=value pairs; values are parsed as JSON when possible")
    return parser.parse_args(argv)


def _tool_arguments(pairs: list[str]) -> dict:
    out: dict = {}
    for pair in pairs:
        if "=" not in pair:
            raise PriceSentryError(f"Argument must be key=value: {pair!r}")
        key, raw = pair.split("=", 1)
        try:
            out[key] = json.loads(raw)
        except ValueError:
            out[key] = raw
    return out


def _print_check_table(data: dict) -> None:
    print(f"{'STATUS':<12} {'STOCK':<9} {'PRICE':<10} {'CURRENCY':<8} SOURCE")
    for row in data.get("results") or []:
        price = "" if row.get("advertised_price") is None else f"{row['advertised_price']:.2f}"
        print(f"{str(row.get('fetch_status', '')):<12} {str(row.get('stock_state', '')):<9} {price:<10} {str(row.get('currency') or ''):<8} {row.get('source_url', '')}")


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    client = PriceSentryClient(args.base_url, args.api_key)
    try:
        if args.command == "plans":
            data = client.plans()
            if args.json:
                print(json.dumps(data, indent=2))
            else:
                for plan in data.get("plans", []):
                    print(f"{plan['name']}: ${plan['monthly_usd']}/mo, {plan['sku_limit']:,} SKUs, ${plan['annual_usd']}/yr")
                print(f"Free checker: {data.get('free_checker_limit')} URLs; trial: {data.get('trial_days')} days; API surcharge: {data.get('api_surcharge_pct')}%")
        elif args.command == "check":
            data = client.check(args.urls)
            if args.json:
                print(json.dumps(data, indent=2))
            else:
                _print_check_table(data)
        elif args.command == "items":
            data = client.items()
            print(json.dumps(data, indent=2))
        elif args.command == "mcp-tools":
            data = client.mcp_tools()
            if args.json:
                print(json.dumps(data, indent=2))
            else:
                for tool in ((data.get("result") or {}).get("tools") or []):
                    print(f"{tool['name']}: {tool.get('description', '')}")
        elif args.command == "mcp-call":
            data = client.mcp_call(args.tool, _tool_arguments(args.arguments))
            print(json.dumps(data, indent=2))
    except PriceSentryError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

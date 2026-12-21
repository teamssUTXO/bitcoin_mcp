"""Record real API responses used by the analyzer tests.

Run from the repo root:  uv run python tests/record_fixtures.py [SCENARIO ...]
With no argument every scenario is recorded again.
Each scenario calls one analyzer method against the live APIs and saves every
response it fetched to tests/fixtures/<scenario>.json, keyed by URL. The tests
replay those files, so they need no network.
"""
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

from bitcoin_mcp.api.client import APIClient  # noqa: E402
from bitcoin_mcp.api.mempool_client import get_mempool_client  # noqa: E402
from bitcoin_mcp.api import close_all_api_clients  # noqa: E402
from bitcoin_mcp.core.blocks import BlockAnalyzer  # noqa: E402
from bitcoin_mcp.core.market import MarketAnalyzer  # noqa: E402
from bitcoin_mcp.core.mining import MiningPoolAnalyzer  # noqa: E402
from bitcoin_mcp.core.network import NetworkAnalyzer  # noqa: E402
from bitcoin_mcp.core.transactions import TransactionAnalyzer  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures"
WANTED = set(sys.argv[1:])  # scenario names to record; empty means all

# First transaction between two people (block 170): P2PK input and outputs.
P2PK_TXID = "f4184fc596403b9d638783cf57adfe4c75c605f6356fbc91338530e9831e9e16"


def shrink(url: str, data):
    """Drop large fields no analyzer reads, to keep fixtures small."""
    if "/coins/bitcoin?" in url and isinstance(data, dict):
        data.pop("description", None)
        data["description"] = {"en": "Bitcoin is the first decentralized cryptocurrency."}
        data.pop("status_updates", None)
        data.pop("image", None)
        data.get("market_data", {}).pop("sparkline_7d", None)
    if "/mining/pool/" in url and isinstance(data, dict):
        data.get("pool", {})["addresses"] = data.get("pool", {}).get("addresses", [])[:3]
    if url.endswith("/latestblock") and isinstance(data, dict):
        data["txIndexes"] = data.get("txIndexes", [])[:3]
    if "/search/trending" in url and isinstance(data, dict):
        for key in ("coins", "categories", "nfts"):
            data[key] = data.get(key, [])[:3]
        for coin in data["coins"]:
            coin.get("item", {}).get("data", {}).pop("sparkline", None)
        for item in data["categories"] + data["nfts"]:
            item.get("data", {}).pop("sparkline", None)
    if url.endswith("/mempool") and isinstance(data, dict):
        data["fee_histogram"] = data.get("fee_histogram", [])[:5]
    if "/rawaddr/" in url and isinstance(data, dict):
        data["txs"] = data.get("txs", [])[:5]
    return data


async def record(name: str, call):
    if WANTED and name not in WANTED:
        return
    recorded = {}
    original = APIClient.get

    async def capture(self, endpoint):
        data = await original(self, endpoint)
        url = f"{self.base_url}{endpoint}"
        recorded[url] = shrink(url, json.loads(json.dumps(data)))
        return data

    APIClient.get = capture
    try:
        output = await call()
    finally:
        APIClient.get = original
    path = FIXTURES / f"{name}.json"
    path.write_text(json.dumps(recorded, indent=1, sort_keys=True), encoding="utf-8")
    print(f"{name}: {len(recorded)} response(s), {path.stat().st_size // 1024} KiB, output {len(output or '')} chars")


async def find_segwit_tx(mempool):
    tip = await mempool.get("/blocks/tip/hash")
    txids = await mempool.get(f"/block/{tip}/txids")
    for txid in txids[1:40]:
        tx = await mempool.get(f"/tx/{txid}")
        if tx["weight"] < tx["size"] * 4 and len(tx["vout"]) <= 4:
            address = next(o["scriptpubkey_address"] for o in tx["vout"] if o.get("scriptpubkey_address"))
            return txid, address
    raise AssertionError("no small segwit tx found in the tip block")


async def main():
    FIXTURES.mkdir(exist_ok=True)
    mempool = get_mempool_client()

    # A recent SegWit transaction (vsize < size) and one of its output addresses.
    segwit_txid, address = None, None
    if not WANTED or WANTED & {"tx_segwit", "address_transactions"}:
        segwit_txid, address = await find_segwit_tx(mempool)

    blocks, txs, mining, market = BlockAnalyzer(), TransactionAnalyzer(), MiningPoolAnalyzer(), MarketAnalyzer()
    await record("network_state", NetworkAnalyzer().get_network_stats)
    await record("blocks_latest", blocks.get_latest_blocks_info)
    await record("block_latest_summary", blocks.get_latest_block_summary)
    await record("tx_p2pk", lambda: txs.get_tx_inputs_outputs(P2PK_TXID))
    await record("tx_segwit", lambda: txs.get_tx_info(segwit_txid))
    await record("address_transactions", lambda: txs.get_address_transactions(address))
    await record("mining_pools_rank", mining.get_mining_pools_ranking)
    await record("mining_hashrates", mining.get_mining_pool_hashrates)
    await record("mining_pool_foundryusa", lambda: mining.get_pool_by_slug("foundryusa"))
    await record("market_sentiment", market.get_market_sentiment)
    await record("market_trending", market.get_trending_coins)
    await close_all_api_clients()


if __name__ == "__main__":
    asyncio.run(main())

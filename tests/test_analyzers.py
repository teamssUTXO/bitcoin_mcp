"""Analyzer output tests, replayed from real API responses in tests/fixtures/.

Refresh the fixtures with `uv run python tests/record_fixtures.py`.
"""
import json
import math
import re
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch


from bitcoin_mcp.api.client import APIClient  # noqa: E402
from bitcoin_mcp.core.blocks import BlockAnalyzer  # noqa: E402
from bitcoin_mcp.core.market import MarketAnalyzer  # noqa: E402
from bitcoin_mcp.core.mining import MiningPoolAnalyzer  # noqa: E402
from bitcoin_mcp.core.network import NetworkAnalyzer  # noqa: E402
from bitcoin_mcp.core.transactions import TransactionAnalyzer  # noqa: E402

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def load(name: str) -> dict:
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


def response(name: str, url_part: str):
    return next(data for url, data in load(name).items() if url_part in url)


def utc_day(timestamp: int) -> str:
    return datetime.fromtimestamp(int(timestamp), timezone.utc).strftime("%Y-%m-%d")


class FixtureTest(unittest.IsolatedAsyncioTestCase):
    """Serve APIClient.get from one fixture file; fail on any URL it lacks."""

    fixture: str

    def setUp(self):
        self.responses = load(self.fixture)  # tests may edit it before calling the analyzer

        async def fake_get(client, endpoint):
            return self.responses[f"{client.base_url}{endpoint}"]

        patcher = patch.object(APIClient, "get", fake_get)
        patcher.start()
        self.addCleanup(patcher.stop)


class TestLatestBlocks(FixtureTest):
    fixture = "blocks_latest"

    async def test_lists_ten_blocks_and_one_aggregate(self):
        blocks = response(self.fixture, "/v1/blocks")
        out = await BlockAnalyzer().get_latest_blocks_info()

        self.assertTrue(out.startswith("## Last 10 Blocks"))
        block_lines = [line for line in out.splitlines() if re.match(r"^\d+ \| ", line)]
        self.assertEqual([int(line.split(" | ")[0]) for line in block_lines], [b["height"] for b in blocks[:10]])
        self.assertEqual(out.count("## Aggregate Statistics"), 1)
        self.assertLess(len(out), 1500)  # one line per block

    async def test_size_in_megabytes_and_time_in_utc(self):
        first = response(self.fixture, "/v1/blocks")[0]
        out = await BlockAnalyzer().get_latest_blocks_info()

        self.assertIn(f"| {first['size'] / 1_000_000:.2f} MB |", out)
        self.assertIn(f"{first['height']} | {utc_day(first['timestamp'])} ", out)
        self.assertNotIn(str(first["timestamp"]), out)


class TestLatestBlockSummary(FixtureTest):
    fixture = "block_latest_summary"

    async def test_timestamp_is_utc(self):
        block = response(self.fixture, "/latestblock")
        out = await BlockAnalyzer().get_latest_block_summary()

        self.assertIn(f"Timestamp: {utc_day(block['time'])}", out)
        self.assertIn(" UTC (", out)


class TestTransactionP2PK(FixtureTest):
    fixture = "tx_p2pk"

    async def test_p2pk_scripts_are_not_coinbase_or_op_return(self):
        txid = re.search(r"/tx/(\w+)", next(iter(load(self.fixture)))).group(1)
        out = await TransactionAnalyzer().get_tx_inputs_outputs(txid)

        self.assertNotIn("OP_RETURN", out)
        self.assertNotIn("Coinbase", out)
        self.assertEqual(out.count("P2PK script (no address)"), 3)  # 1 input, 2 outputs


class TestTransactionSegwit(FixtureTest):
    fixture = "tx_segwit"

    async def test_fee_rate_uses_virtual_size(self):
        tx = response(self.fixture, "/tx/")
        vsize = math.ceil(tx["weight"] / 4)
        self.assertLess(vsize, tx["size"])  # the fixture must be a real SegWit tx

        out = await TransactionAnalyzer().get_tx_info(tx["txid"])

        self.assertIn(f"Fee Rate: {tx['fee'] / vsize:.2f} sat/vB", out)
        self.assertIn(f"Virtual Size: {vsize} vB", out)


class TestAddressTransactions(FixtureTest):
    fixture = "address_transactions"

    async def test_reports_net_change_not_only_spent_amount(self):
        url, data = next(iter(load(self.fixture).items()))
        address = url.rsplit("/", 1)[1].split("?")[0]
        out = await TransactionAnalyzer().get_address_transactions(address)

        self.assertIn("?limit=10", url)  # only the transactions shown are downloaded
        self.assertIn(f"({data['n_tx']:,} in total)", out)
        for tx in data["txs"]:
            self.assertIn(f"| {tx['result']:+,} sat | {tx['hash']}", out)
        self.assertTrue(any(tx["result"] > 0 for tx in data["txs"]))  # a receive, which used to show 0
        self.assertLess(len(out), 120 * (len(data["txs"]) + 2))  # one short line per transaction


class TestMiningRanking(FixtureTest):
    fixture = "mining_pools_rank"

    async def test_share_is_of_all_network_blocks_and_slug_is_shown(self):
        data = response(self.fixture, "/mining/pools/")
        top = data["pools"][0]
        out = await MiningPoolAnalyzer().get_mining_pools_ranking()

        self.assertIn(f"(slug: {top['slug']})", out)
        self.assertIn(f"Blocks: {top['blockCount']} ({top['blockCount'] / data['blockCount'] * 100:.2f}% of network)", out)


class TestMiningHashrates(FixtureTest):
    fixture = "mining_hashrates"

    async def test_averages_every_week_and_sorts_by_hashrate(self):
        entries = response(self.fixture, "/hashrate/pools/")
        weeks = len({e["timestamp"] for e in entries})
        out = await MiningPoolAnalyzer().get_mining_pool_hashrates()

        self.assertIn(f"average over the last {weeks} weeks", out)
        hashrates = [float(h) for h in re.findall(r"Hashrate: ([\d.]+) EH/s", out)]
        self.assertEqual(len(hashrates), 10)
        self.assertEqual(hashrates, sorted(hashrates, reverse=True))
        self.assertNotIn("mois", out)


class TestMiningPoolBySlug(FixtureTest):
    fixture = "mining_pool_foundryusa"

    async def test_hashrate_unit_and_share_percentage(self):
        data = response(self.fixture, "/mining/pool/")
        out = await MiningPoolAnalyzer().get_pool_by_slug("foundryusa")

        self.assertIn(f"Hashrate: {data['estimatedHashrate'] / 1e18:.2f} EH/s", out)
        self.assertIn(f"Network Share (all time): {data['blockShare']['all'] * 100:.2f}%", out)


class TestMarketSentiment(FixtureTest):
    fixture = "market_sentiment"

    async def test_fear_greed_days_are_past_dates(self):
        days = response(self.fixture, "/fng/")["data"]
        out = await MarketAnalyzer().get_market_sentiment()

        self.assertNotIn("J+", out)
        for day in days[:7]:
            self.assertIn(f"{utc_day(day['timestamp'])}: {day['value']} - {day['value_classification']}", out)


class TestMarketData(FixtureTest):
    fixture = "market_sentiment"  # also holds the /coins/bitcoin response

    async def test_report_is_compact(self):
        market = response(self.fixture, "/coins/bitcoin")["market_data"]
        out = await MarketAnalyzer().get_btc_market_data()

        self.assertIn(f"Current Price: ${market['current_price']['usd']:,.2f}", out)
        self.assertIn(f"7d {market['price_change_percentage_7d_in_currency']['usd']:+.2f}%", out)
        self.assertNotIn("Description", out)
        self.assertLess(len(out), 1200)


class TestMarketTrending(FixtureTest):
    fixture = "market_trending"

    async def test_coins_rank_from_one_without_double_dollar(self):
        coins = response(self.fixture, "/search/trending")["coins"]
        out = await MarketAnalyzer().get_trending_coins()

        self.assertNotIn("$$", out)
        self.assertIn(f"\n1 | {coins[0]['item']['name']} ({coins[0]['item']['symbol']}) | ", out)
        self.assertNotIn("\n0 | ", out)
        self.assertLess(len(out), 1500)  # one line per coin, no descriptions

    async def test_categories_amounts_are_formatted(self):
        category = response(self.fixture, "/search/trending")["categories"][0]["data"]
        out = await MarketAnalyzer().get_trending_categories()

        self.assertIn(f"Market Cap: ${category['market_cap']:,.0f}\n", out)
        self.assertIn(f"24h Volume: ${category['total_volume']:,.0f}\n", out)

    async def test_nft_change_is_a_rounded_percentage(self):
        nft = response(self.fixture, "/search/trending")["nfts"][0]["data"]
        out = await MarketAnalyzer().get_trending_nfts()

        self.assertIn(f"24h Change: {float(nft['floor_price_in_usd_24h_percentage_change']):+.2f}%", out)


class TestNetwork(FixtureTest):
    fixture = "network_state"

    def part(self, url_part):
        return next(data for url, data in self.responses.items() if url_part in url)

    async def test_overview_comes_from_mempool_space_with_correct_units(self):
        hashrate = self.part("/hashrate/3d")
        tip = int(self.part("/blocks/tip/height"))
        out = await NetworkAnalyzer().get_network_stats()

        self.assertTrue(all("mempool.space" in url for url in self.responses))
        self.assertIn(f"Block Height: {tip:,}\n", out)
        self.assertIn(f"Hashrate: {hashrate['currentHashrate'] / 1e18:.2f} EH/s", out)
        # 144 blocks at the post-2024 subsidy of 3.125 BTC
        self.assertIn("New Supply (block subsidy): 450.00000000 BTC", out)

    async def test_issued_supply_is_computed_from_height(self):
        tip = int(self.part("/blocks/tip/height"))
        self.assertGreaterEqual(tip, 840_000)  # 4th halving epoch
        expected_btc = 19_687_500 + (tip - 840_000 + 1) * 3.125
        out = await NetworkAnalyzer().get_network_stats()

        self.assertIn(f"Issued Supply: {expected_btc:,.8f} BTC", out)

    async def test_health_is_excellent_on_a_normal_day(self):
        out = await NetworkAnalyzer().get_network_health()

        self.assertTrue(out.startswith("Network Status: Excellent (100/100)"))
        self.assertIn("No issues detected", out)

    async def test_health_flags_hashrate_drop_and_congestion(self):
        self.part("/difficulty-adjustment")["difficultyChange"] = -15.0
        self.part("/api/mempool")["vsize"] = 200_000_000  # 200 blocks of backlog

        out = await NetworkAnalyzer().get_network_health()

        self.assertTrue(out.startswith("Network Status: Fair (55/100)"))
        self.assertIn("Hashrate dropping (estimated difficulty change -15.0%)", out)
        self.assertIn("Congested mempool (~200 blocks of backlog)", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)

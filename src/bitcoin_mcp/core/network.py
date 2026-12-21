import asyncio
import math
from datetime import datetime, timezone
from typing import Optional

from bitcoin_mcp.api.mempool_client import get_mempool_client
from bitcoin_mcp.config import Config
from bitcoin_mcp.data.network_dataclasses import DataNetworkFees, DataNetworkState

HALVING_INTERVAL: int = 210_000
MAX_SUPPLY_BTC: int = 21_000_000
BLOCKS_PER_DAY: int = 144
MAX_BLOCK_VSIZE: int = 1_000_000  # vbytes


def issued_supply_sats(tip_height: int) -> int:
    """Total block subsidy issued from the genesis block up to `tip_height` included."""
    supply, subsidy, blocks_left = 0, 50 * Config.SATOSHI, tip_height + 1
    while blocks_left > 0 and subsidy > 0:
        blocks: int = min(HALVING_INTERVAL, blocks_left)
        supply += blocks * subsidy
        blocks_left -= blocks
        subsidy //= 2
    return supply


class NetworkAnalyzer:
    """Bitcoin Network Analyzer"""

    def __init__(self):
        """
        Initialize Bitcoin Network Analyzer.
        """
        self.mempool = get_mempool_client()

    async def _get_network_state(self) -> DataNetworkState:
        """Fetch every mempool.space endpoint the network tools need, concurrently."""
        tip, adjustment, hashrate, rewards, mempool, prices = await asyncio.gather(
            self.mempool.get_block_tip_height(),
            self.mempool.get_difficulty_adjustment(),
            self.mempool.get_network_hashrate(),
            self.mempool.get_reward_stats(BLOCKS_PER_DAY),
            self.mempool.get_mempool_info(),
            self.mempool.get_prices(),
        )
        return DataNetworkState.from_data(int(tip), adjustment, hashrate, rewards, mempool, prices)

    async def get_network_stats(self) -> Optional[str]:
        """
        Retrieves an overview of the Bitcoin network (source: mempool.space).

        Returns:
            A Markdown formatted string including:
            - Block height, market price, hashrate and difficulty.
            - Difficulty epoch progress and the estimated next adjustment.
            - Activity of the last 144 blocks (~24h): transactions, fees, new supply, miner revenue.
            - Mempool backlog (pending transactions, size, fees).
            - Issued supply, computed from the block height.
            Raises APIError if an API call fails.
        """
        state: DataNetworkState = await self._get_network_state()

        retarget_date: str = datetime.fromtimestamp(state.retarget_date_ms / 1000, timezone.utc).strftime(
            '%Y-%m-%d %H:%M UTC') if state.retarget_date_ms else "N/A"
        subsidy_sats: int = state.window_reward_sats - state.window_fees_sats
        revenue_btc: float = state.window_reward_sats / Config.SATOSHI
        backlog_blocks: int = math.ceil(state.mempool_vsize / MAX_BLOCK_VSIZE)
        supply_btc: float = issued_supply_sats(state.tip_height) / Config.SATOSHI

        result: str = (
            f"## Bitcoin Network Overview\n"
            f"Block Height: {state.tip_height:,}\n"
            f"Market Price: ${state.price_usd:,.0f}\n"
            f"Hashrate: {state.hashrate_hs / 1e18:.2f} EH/s\n"
            f"Difficulty: {state.difficulty / 1e12:.2f} T\n\n"
            f"## Difficulty Adjustment\n"
            f"Next Adjustment: block {state.retarget_height:,} "
            f"(in {state.retarget_remaining_blocks} blocks, ~{retarget_date})\n"
            f"Epoch Progress: {state.epoch_progress_pct:.2f}%\n"
            f"Average Block Time (this epoch): {state.avg_block_minutes:.2f} min (target: 10 min)\n"
            f"Estimated Difficulty Change: {state.difficulty_change_pct:+.2f}%\n\n"
            f"## Last {state.window_blocks} Blocks (~24h)\n"
            f"Transactions: {state.window_tx_count:,}\n"
            f"Fees: {state.window_fees_sats / Config.SATOSHI:.8f} BTC\n"
            f"New Supply (block subsidy): {subsidy_sats / Config.SATOSHI:.8f} BTC\n"
            f"Miner Revenue: {revenue_btc:.2f} BTC | ${revenue_btc * state.price_usd:,.0f}\n\n"
            f"## Mempool\n"
            f"Pending Transactions: {state.mempool_tx_count:,}\n"
            f"Size: {state.mempool_vsize / 1e6:.2f} vMB (~{backlog_blocks} blocks)\n"
            f"Pending Fees: {state.mempool_fees_sats / Config.SATOSHI:.8f} BTC\n\n"
            f"## Supply\n"
            f"Issued Supply: {supply_btc:,.8f} BTC ({supply_btc / MAX_SUPPLY_BTC * 100:.2f}% of 21M)"
        )
        return result


    async def get_network_recommended_fees(self) -> Optional[str]:
        """
        Retrieves current recommended Bitcoin transaction fees.

        Returns:
            A Markdown formatted string including:
            - Fee rates (sat/vB) for different priority levels (Fast, Half-hour, Standard, Economy).
            - Estimated total cost in BTC for a standard transaction (250 vBytes).
            Returns None if data is missing. Raises APIError if an API call fails.
        """
        data: dict = await self.mempool.get_recommended_fees()
        if not data:
            return None

        tx_size: int = 250 # standard transaction size
        infos: DataNetworkFees = DataNetworkFees.from_data(data)

        costs: dict = {
            'Fast (~10 min)': infos.fastest * tx_size,
            'Half-Hour': infos.half_hour * tx_size,
            'Standard (~1h)': infos.hour * tx_size,
            'Economy': infos.economy * tx_size
        }

        result: str = (
            f"## Recommended Transaction Fees\n"
            f"Fastest (~10 min): {infos.fastest} sat/vB | Cost: ~{list(costs.values())[0]} sats\n"
            f"Half-Hour (~30 min): {infos.half_hour} sat/vB | Cost: ~{list(costs.values())[1]} sats\n"
            f"Standard (~60 min): {infos.hour} sat/vB | Cost: ~{list(costs.values())[2]} sats\n"
            f"Economy: {infos.economy} sat/vB | Cost: ~{list(costs.values())[3]} sats\n"
        )

        return result


    async def get_network_health(self) -> Optional[str]:
        """
        Evaluates the overall health and stability of the Bitcoin network (source: mempool.space).

        Returns:
            A formatted string including:
            - A health score (0-100) and status (Excellent, Good, Fair, Poor).
            - The indicators behind the score: average block time, estimated difficulty change,
              mempool backlog and transactions of the last 144 blocks.
            - A list of detected issues, or a confirmation that none were detected.
            Raises APIError if an API call fails.
        """
        state: DataNetworkState = await self._get_network_state()

        health_score: int = 100
        issues: list[str] = []

        if state.avg_block_minutes > 15:
            health_score -= 20
            issues.append(f"Slow blocks ({state.avg_block_minutes:.1f} min)")
        elif state.avg_block_minutes < 5:
            health_score -= 10
            issues.append(f"Fast blocks ({state.avg_block_minutes:.1f} min)")

        # Difficulty tracks hashrate: a large expected drop means miners are leaving.
        if state.difficulty_change_pct < -10:
            health_score -= 30
            issues.append(f"Hashrate dropping (estimated difficulty change {state.difficulty_change_pct:+.1f}%)")

        backlog_blocks: int = math.ceil(state.mempool_vsize / MAX_BLOCK_VSIZE)
        if backlog_blocks > BLOCKS_PER_DAY:
            health_score -= 15
            issues.append(f"Congested mempool (~{backlog_blocks} blocks of backlog)")

        if state.window_tx_count < 100_000:
            health_score -= 15
            issues.append("Low transaction volume")

        status: str = "Excellent" if health_score >= 90 else \
            "Good" if health_score >= 70 else \
                "Fair" if health_score >= 50 else "Poor"

        result: str = (
            f"Network Status: {status} ({health_score}/100)\n"
            f"Average Block Time (this epoch): {state.avg_block_minutes:.2f} min\n"
            f"Estimated Difficulty Change: {state.difficulty_change_pct:+.2f}%\n"
            f"Mempool Backlog: ~{backlog_blocks} blocks\n"
            f"Transactions (last {state.window_blocks} blocks): {state.window_tx_count:,}\n"
        )
        result += ("Issues: " + ", ".join(issues)) if issues else "No issues detected"
        return result


# Singleton instance for the analyzer
_network_analyser_instance = None

def get_network_analyser_client() -> NetworkAnalyzer:
    """Get or create the Network Analyzer client singleton instance."""
    global _network_analyser_instance
    if _network_analyser_instance is None:
        _network_analyser_instance = NetworkAnalyzer()
    return _network_analyser_instance
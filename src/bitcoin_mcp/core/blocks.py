from typing import Optional
from datetime import datetime, timezone

from bitcoin_mcp.api.blockchain_client import get_blockchain_client
from bitcoin_mcp.api.mempool_client import get_mempool_client

from bitcoin_mcp.data.blocks_dataclasses import DataLatestBlock, DataLatestBlocks


class BlockAnalyzer:
    """Bitcoin Blocks Analyzer"""

    def __init__(self):
        """
        Initialize Blocks Analyzer.
        """
        self.mempool = get_mempool_client()
        self.blockchain = get_blockchain_client()

    async def get_latest_block_summary(self) -> Optional[str]:
        """
        Retrieves a summary of the most recently mined block.

        Returns:
            A Markdown formatted string including:
            - Block height and unique hash.
            - Detailed timestamp (UTC and relative time).
            - Internal block index.
            Returns None if data is missing. Raises APIError if an API call fails.
        """
        data: dict = await self.blockchain.get_latest_block()
        if not data:
            return None

        infos: DataLatestBlock = DataLatestBlock.from_data(data)

        if infos.timestamp:
            mined_at = datetime.fromtimestamp(infos.timestamp, timezone.utc)
            date_str: str = mined_at.strftime('%Y-%m-%d %H:%M:%S UTC')
            minutes_ago: int = int((datetime.now(timezone.utc) - mined_at).total_seconds() // 60)
            time_ago_str: str = f"{minutes_ago} minutes"
        else:
            date_str, time_ago_str = "N/A", "N/A"

        result: str = (
            f"## Latest Mined Block\n"
            f"Height: {infos.height}\n"
            f"Hash: {infos.hash}\n"
            f"Timestamp: {date_str} ({time_ago_str} ago)\n"
            f"Block Index: {infos.block_index}"
        )
        return result

    async def get_block_by_height(self, height: int) -> Optional[str]:
        """
        Retrieves the block hash for a specific block height.

        Args:
            height: The height of the block to search for.

        Returns:
            A formatted string containing the block height and its corresponding hash.
            Raises APIError if the block is not found or an API call fails.
        """
        block_hash: str = await self.mempool.get_block_height(height)
        if not block_hash:
            return None

        return f"Block Hash #{height:,}: {block_hash}"

    async def get_latest_blocks_info(self) -> Optional[str]:
        """
        Retrieves detailed information and statistics for the last 10 mined blocks.

        Returns:
            A Markdown formatted string including:
            - Individual block details (Height, ID, Timestamp, TX count).
            - Technical data per block (Size, Weight, Fees, Reward, Pool name).
            - Aggregate statistics (Total/average transactions, average size, and average block time).
            Returns None if data is empty. Raises APIError if an API call fails.
        """
        data: list = await self.mempool.get_blocks_info()
        if not data:
            return None

        blocks: list = data[:10]  # the API returns 15 blocks
        infos: DataLatestBlocks = DataLatestBlocks.from_data(blocks)

        result: list = [f"## Last {len(blocks)} Blocks Details"]

        total_tx: int = sum(infos.txs_count)
        avg_tx: float = total_tx / len(blocks)
        avg_size_mb: float = sum(infos.sizes) / len(blocks) / 1_000_000

        if len(infos.timestamps) >= 2:
            # Blocks come newest first: average gap between consecutive blocks.
            avg_time: float = (infos.timestamps[0] - infos.timestamps[-1]) / (len(infos.timestamps) - 1) / 60
        else:
            avg_time: float = 0.0

        for i in range(len(blocks)):
            mined_at: str = datetime.fromtimestamp(infos.timestamps[i], timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')
            result.append(
                f"#### Block {infos.heights[i]} | {infos.ids[i]}\n"
                f"Time: {mined_at}\n"
                f"Transactions: {infos.txs_count[i]}\n"
                f"Size: {infos.sizes[i] / 1_000_000:.2f} MB | Weight: {infos.weights[i]} WU\n"
                f"Fees: {infos.totalsFees[i]} sat total | {infos.avgsFeeRate[i]} sat/vB avg\n"
                f"Reward: {infos.rewards[i]} sat\n"
                f"Pool: {infos.pools_slug[i]}\n"
                f"Nonce: {infos.nonces[i]}\n"
            )

        result.append(
            f"## Aggregate Statistics\n"
            f"Total Transactions: {total_tx}\n"
            f"Average per Block: {avg_tx:.0f}\n"
            f"Average Size: {avg_size_mb:.2f} MB\n"
            f"Average Block Time: {avg_time:.2f} min"
        )

        return "\n".join(result)


# Singleton instance for the analyzer
_blocks_analyser_instance = None

def get_blocks_analyser_client() -> BlockAnalyzer:
    """Get or create the Blocks Analyzer client singleton instance."""
    global _blocks_analyser_instance
    if _blocks_analyser_instance is None:
        _blocks_analyser_instance = BlockAnalyzer()
    return _blocks_analyser_instance
from typing import Optional

from bitcoin_mcp.api.mempool_client import get_mempool_client

from bitcoin_mcp.data.mining_dataclasses import DataRankingMiningPools, DataHashratesMiningPools, DataMiningPoolBySlug


class MiningPoolAnalyzer:
    """Mining Pools Analyzer"""

    def __init__(self):
        """
        Initialize Mining Pools Analyzer.
        """
        self.mempool = get_mempool_client()


    async def get_mining_pools_ranking(self) -> Optional[str]:
        """
        Retrieves the top 10 Bitcoin mining pools based on 3-month performance.

        Returns:
            A Markdown formatted string including:
            - A ranked list of the top 10 mining pools.
            - Block count and network share percentage per pool.
            - Total blocks mined by the top 10 pools combined.
            Returns None if data is empty. Raises APIError if an API call fails.
        """
        data: dict = await self.mempool.get_mining_pools_rank()
        if not data:
            return None

        infos: DataRankingMiningPools = DataRankingMiningPools.from_data(data)

        network_blocks: int = data.get("blockCount") or sum(p.get("blockCount", 0) for p in infos.pools)
        top10_blocks: int = sum(p.get("blockCount", 0) for p in infos.top10_pools)

        result: str = "## Top Mining Pools (Blocks Mined, Last 3 Months)\n"

        for i, pool in enumerate(infos.top10_pools, 1):
            name: str = pool.get('name', 'Unknown')
            slug: str = pool.get('slug', '')
            block_count: int = pool.get('blockCount', 0)
            percentage: float = (block_count / network_blocks * 100) if network_blocks > 0 else 0

            result += f"#{i} {name} (slug: {slug})\n"
            result += f"Blocks: {block_count} ({percentage:.2f}% of network)\n"
        result += f"\nTop 10 Blocks: {top10_blocks} of {network_blocks} network blocks\n"

        return result

    async def get_mining_pool_hashrates(self) -> Optional[str]:
        """
        Retrieves the estimated hashrate for the top 10 mining pools over 3 months.

        Returns:
            A formatted string including:
            - A ranked list of pools by hashrate.
            - Average hashrate per pool expressed in EH/s (Exahashes per second).
            - Each pool's percentage share of the total network hashrate.
            Returns None if data is empty. Raises APIError if an API call fails.
        """
        data: list = await self.mempool.get_mining_pools_hashrate()
        if not data:
            return None

        infos: DataHashratesMiningPools = DataHashratesMiningPools.from_data(data)

        result: str = f"=== Mining Pools Hashrate (average over the last {infos.weeks} weeks) ===\n"

        for i, pool in enumerate(infos.pools, 1):
            hashrate_ehs: float = pool["avgHashrate"] / 1e18
            result += f"#{i} {pool['poolName']}\n"
            result += f"Hashrate: {hashrate_ehs:.2f} EH/s | Network Share: {pool['share'] * 100:.2f}%\n"

        return result

    async def get_top_pool(self) -> Optional[str]:
        """
        Retrieves detailed information for the #1 ranked Bitcoin mining pool.

        Returns:
            A Markdown formatted string including:
            - Pool name and URL slug.
            - Total blocks mined over the last 3 months.
            - Network dominance percentage compared to all other pools.
            - Official website link for the pool.
            Returns None if data is missing. Raises APIError if an API call fails.
        """
        data: dict = await self.mempool.get_mining_pools_rank()
        if not data:
            return None

        infos: DataRankingMiningPools = DataRankingMiningPools.from_data(data)

        top_pool: dict = infos.pools[0]

        top_pool_name: str = top_pool.get('name', 'Unknown')
        top_pool_slug: str = top_pool.get('slug', 'Unknown')
        top_pool_block_count: int = top_pool.get('blockCount', 0)
        top_pool_link: str = top_pool.get('link', "")

        total_blocks: int = sum(p.get('blockCount', 0) for p in infos.pools)
        dominance_percentage: float = (top_pool_block_count / total_blocks * 100) if total_blocks > 0 else 0

        result: str = (
            f"## Top Mining Pool\n"
            f"Name: {top_pool_name}\n"
            f"Slug: {top_pool_slug}\n"
            f"Blocks Mined (3-Month): {top_pool_block_count}\n"
            f"Network Dominance: {dominance_percentage:.2f}%\n"
            f"Link: {top_pool_link}\n"
        )
        return result

    async def get_pool_by_slug(self, pool_slug: str) -> Optional[str]:
        """
        Retrieves detailed information for a specific mining pool using its slug.

        Args:
            pool_slug: The URL-friendly name (slug) of the mining pool.

        Returns:
            A Markdown formatted string including:
            - Pool name and official website link.
            - Real-time technical performance (auto-scaled hashrate units).
            - Block statistics (total blocks found and network share).
            - A list of known Bitcoin addresses associated with the pool.
            Raises APIError if the pool is not found or an API call fails.
        """
        data: dict = await self.mempool.get_mining_pool_info_by_slug(pool_slug.lower())
        if not data:
            return None

        infos: DataMiningPoolBySlug = DataMiningPoolBySlug.from_data(data)

        hashrate: float = infos.hashrate or 0
        units: list = ["H/s", "KH/s", "MH/s", "GH/s", "TH/s", "PH/s", "EH/s", "ZH/s"]
        unit_index: int = 0
        while hashrate >= 1000 and unit_index < len(units) - 1:
            hashrate /= 1000
            unit_index += 1
        formatted_hashrate: str = f"{hashrate:.2f} {units[unit_index]}"

        if infos.addresses:
            addr_list: str = "\n".join([f"  - {addr}" for addr in infos.addresses])
        else:
            addr_list: str = "  - No listed adresses"

        result: str = (
            f"## Mining Pool Details\n"
            f"Name: {infos.name}\n"
            f"Website: {infos.link}\n\n"
            f"## Technical Performance\n"
            f"Hashrate: {formatted_hashrate}\n\n"
            f"## Block Statistics\n"
            f"Blocks Found (all time): {infos.block_count}\n"
            f"Network Share (all time): {infos.block_share * 100:.2f}%\n"
            f"Network Share (last week): {infos.block_share_1w * 100:.2f}%\n\n"
            f"## Pool Addresses\n"
            f"{addr_list}"
        )
        return result


    async def get_mining_statistics(self) -> Optional[str]:
        """
        Retrieves global statistics and distribution metrics for Bitcoin mining.

        Returns:
            A Markdown formatted string including:
            - Network overview (Active pools count and total blocks mined).
            - Network dominance (Leader pool name and its percentage share).
            - Power distribution (Comparison between the leader and average pools).
            Returns None if data is empty. Raises APIError if an API call fails.
        """
        data: dict = await self.mempool.get_mining_pools_rank()
        if not data:
            return None

        infos: DataRankingMiningPools = DataRankingMiningPools.from_data(data)

        num_pools: int = len(infos.pools)

        total_blocks: int = sum(p.get("blockCount", 0) for p in infos.pools)
        avg_blocks_per_pool: float = total_blocks / num_pools if num_pools > 0 else 0

        top_pool: dict = max(infos.pools, key=lambda x: x.get('blockCount', 0))
        top_pool_name: str = top_pool.get('name', 'Unknown')
        top_pool_blocks: int = top_pool.get('blockCount', 0)

        bottom_pool: dict = min(infos.pools, key=lambda x: x.get('blockCount', 0))
        bottom_pool_blocks: int = bottom_pool.get('blockCount', 0)

        dominance_percentage: float = (top_pool_blocks / total_blocks * 100) if total_blocks > 0 else 0

        result: str = (
            f"## Global Mining Statistics (Bitcoin)\n"
            f"Active Pools: {num_pools}\n"
            f"Total Blocks Mined: {total_blocks}\n"
            f"Average per Pool: {avg_blocks_per_pool:.2f}\n\n"
            f"## Network Dominance\n"
            f"Leader: {top_pool_name}\n"
            f"Blocks: {top_pool_blocks} | Dominance: {dominance_percentage:.2f}%\n\n"
            f"## Power Distribution\n"
            f"Smallest Pool: {bottom_pool_blocks} blocks\n"
            f"Leader/Average Ratio: {(top_pool_blocks / avg_blocks_per_pool if avg_blocks_per_pool else 0):.1f}x\n"
        )

        return result


# Singleton instance for the analyzer
_mining_analyser_instance = None

def get_mining_analyser_client() -> MiningPoolAnalyzer:
    """Get or create the Mining Pool Analyzer client singleton instance."""
    global _mining_analyser_instance
    if _mining_analyser_instance is None:
        _mining_analyser_instance = MiningPoolAnalyzer()
    return _mining_analyser_instance
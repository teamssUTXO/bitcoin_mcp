from bitcoin_mcp.core.mining import get_mining_analyser_client


async def get_mining_pools_ranking() -> str:
    """
    Top 10 Bitcoin mining pools by blocks mined over the last 3 months, with their share of the
    network and their slug (for `get_mining_pool`).
    """
    return await get_mining_analyser_client().get_mining_pools_ranking()


async def get_mining_pools_hashrate() -> str:
    """
    Top 10 Bitcoin mining pools by average hashrate (EH/s) over the last 3 months, with their
    share of the network hashrate.
    """
    return await get_mining_analyser_client().get_mining_pool_hashrates()


async def get_top_mining_pool() -> str:
    """
    The #1 Bitcoin mining pool over the last 3 months: name, slug, blocks mined, network
    dominance, website.
    """
    return await get_mining_analyser_client().get_top_pool()


async def get_mining_pool(slug: str) -> str:
    """
    Details of one mining pool by slug (e.g. "foundryusa", "antpool", "f2pool"; slugs come from
    `get_mining_pools_ranking`): hashrate, blocks found, network share, known addresses.
    """
    return await get_mining_analyser_client().get_pool_by_slug(slug)


async def get_mining_statistics() -> str:
    """
    Bitcoin mining landscape over the last 3 months: number of active pools, total blocks,
    leader and its dominance, smallest pool, leader-to-average ratio (centralization).
    """
    return await get_mining_analyser_client().get_mining_statistics()


TOOLS = (
    get_mining_pools_hashrate,
    get_mining_pools_ranking,
    get_mining_statistics,
    get_top_mining_pool,
    get_mining_pool,
)

from bitcoin_mcp.core.network import get_network_analyser_client


async def get_network_overview() -> str:
    """
    Current state of the Bitcoin network: block height, BTC price, hashrate, difficulty and next
    adjustment, activity of the last 144 blocks (~24h: transactions, fees, miner revenue),
    mempool backlog and issued supply. Start here for general "how is Bitcoin doing" questions.
    """
    return await get_network_analyser_client().get_network_stats()


async def get_recommended_fees() -> str:
    """
    Recommended fee rates (sat/vB) for confirmation in ~10 min, ~30 min, ~1 hour and economy,
    with the cost of a typical 250 vB transaction. Use it to answer "how much fee should I pay?".
    """
    return await get_network_analyser_client().get_network_recommended_fees()


async def get_network_health() -> str:
    """
    Health score of the Bitcoin network (0-100, Excellent to Poor) with the indicators behind it:
    average block time, estimated difficulty change, mempool backlog, transaction volume.
    """
    return await get_network_analyser_client().get_network_health()


TOOLS = (
    get_network_overview,
    get_recommended_fees,
    get_network_health,
)

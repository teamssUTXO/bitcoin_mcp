from bitcoin_mcp.core.network import get_network_analyser_client


async def get_bitcoin_network_overview() -> str:
    """
    Use this for general Bitcoin blockchain questions about current state, health, or status.

    Provides a network overview across five areas (source: mempool.space):

    **Network:**
    - Current block height
    - Market price in USD
    - Network hashrate in EH/s (total mining power)
    - Current mining difficulty

    **Difficulty Adjustment:**
    - Block height and estimated date of the next adjustment
    - Progress of the current epoch
    - Average time between blocks in this epoch (target: 10 minutes)
    - Estimated difficulty change

    **Last 144 Blocks (~24 hours):**
    - Number of transactions
    - Total fees in BTC
    - New supply (block subsidy) in BTC
    - Miner revenue in BTC and USD

    **Mempool:**
    - Pending transactions, size in vMB (and how many blocks it would fill), pending fees

    **Supply:**
    - Total BTC issued so far, and its share of the 21 million cap
    """
    return await get_network_analyser_client().get_network_stats()


async def get_bitcoin_network_recommended_fees() -> str:
    """
    Use this to get current recommended Bitcoin transaction fees for different confirmation speed priorities.

    Returns fee recommendations in string format with four priority levels:
    - **Fastest** (~10 minutes): Highest fee for next block inclusion
    - **Half-hour** (~30 minutes): Medium-high fee for confirmation within 30 min
    - **Standard** (~60 minutes): Medium fee for confirmation within 1 hour
    - **Economy**: Lowest fee for non-urgent transactions

    Each recommendation includes:
    - Fee rate in sat/vB (satoshis per virtual byte)
    - Estimated confirmation time
    - Approximate total cost in BTC for a typical transaction

    Fees are dynamic and change based on current network congestion and mempool size.

    Use cases: When you need to know how much to pay for a Bitcoin transaction, to optimize transaction costs vs. speed, or to check if the network is congested.
    """
    return await get_network_analyser_client().get_network_recommended_fees()


async def get_bitcoin_network_health() -> str:
    """
    Use this to get a simplified health assessment of the Bitcoin network with a single score and status label.

    Returns a concise health summary in string format:
    - Network status label ("Excellent", "Good", "Fair" or "Poor")
    - Numerical health score out of 100 (0-100 scale)
    - The indicators behind it: average block time, estimated difficulty change, mempool backlog, transactions of the last 144 blocks
    - Detected issues, if any

    The score starts at 100 and drops for slow or fast blocks, a hashrate drop (estimated difficulty change below -10%), a mempool backlog above one day of blocks, and low transaction volume.
    """
    return await get_network_analyser_client().get_network_health()


TOOLS = (
    get_bitcoin_network_overview,
    get_bitcoin_network_recommended_fees,
    get_bitcoin_network_health,
)

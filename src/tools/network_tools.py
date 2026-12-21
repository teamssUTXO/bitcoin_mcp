from src.core.network import get_network_analyser_client


async def get_bitcoin_network_overview() -> str:
    """
    Use this for general Bitcoin blockchain questions about current state, health, or status.

    Provides comprehensive network overview across five key areas:

    **Network Statistics:**
    - Current market price in USD
    - Network hashrate in TH/s (total mining power)
    - Current mining difficulty
    - Next difficulty adjustment block height

    **Block Metrics:**
    - Blocks mined in the last 24 hours
    - Total blocks in the blockchain
    - Average time between blocks (target: 10 minutes)
    - Average block size in bytes

    **Transaction Activity:**
    - Total transactions in the last 24 hours
    - Estimated BTC sent in 24h
    - Estimated transaction volume in USD

    **Mining Economics:**
    - BTC mined in the last 24 hours (new supply)
    - Total transaction fees collected in 24h (in BTC)
    - Total miner revenue in BTC and USD

    **Supply Information:**
    - Total BTC in circulation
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
    - Network status label (e.g., "Healthy", "Degraded", "Critical")
    - Numerical health score out of 100 (0-100 scale)

    The health score is a composite metric that considers factors like block production consistency, hashrate stability and transactions volume.
    """
    return await get_network_analyser_client().get_network_health()


TOOLS = (
    get_bitcoin_network_overview,
    get_bitcoin_network_recommended_fees,
    get_bitcoin_network_health,
)

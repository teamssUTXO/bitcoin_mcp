from bitcoin_mcp.core.addresses import get_addresses_analyser_client


async def get_info_about_address(address: str) -> str:
    """
    Use this to get comprehensive information about a Bitcoin address including balance, transaction activity, and spending patterns.

    Returns detailed metrics in string format:
    - Current confirmed and unconfirmed balance (in BTC and satoshis)
    - Address category and status
    - Total transaction count (confirmed + mempool)
    - Received outputs count and total amount
    - Spent outputs count and total amount

    Accepts any Bitcoin address format (Legacy, SegWit, Bech32).

    Use cases: When you need a complete snapshot of an address's financial activity and current state.
    """
    return await get_addresses_analyser_client().get_address_info(address)


async def get_address_overview(address: str) -> str:
    """
    Use this to get a simplified overview of a Bitcoin address focusing on balance and cumulative transaction totals.

    Returns detailed metrics in string format:
    - Current balance (in BTC)
    - Total amount ever received (in BTC)
    - Total amount ever sent (in BTC)
    - Total number of transactions

    Accepted Bitcoin address format : base58 or hash160.

    Use cases: When you need a quick financial summary without granular details.
    """
    return await get_addresses_analyser_client().get_address_info_overview(address)


TOOLS = (
    get_info_about_address,
    get_address_overview,
)

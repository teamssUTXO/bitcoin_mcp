from bitcoin_mcp.core.addresses import get_addresses_analyser_client


async def get_address_details(address: str) -> str:
    """
    Detailed state of a Bitcoin address (any format): confirmed balance, pending mempool balance,
    balance category and activity status, transaction count, received and spent outputs.
    """
    return await get_addresses_analyser_client().get_address_info(address)


async def get_address_summary(address: str) -> str:
    """
    Quick summary of a Bitcoin address: current balance, total ever received and sent (BTC),
    and number of transactions.
    """
    return await get_addresses_analyser_client().get_address_info_overview(address)


TOOLS = (
    get_address_details,
    get_address_summary,
)

from bitcoin_mcp.core.transactions import get_transactions_analyser_client


async def get_transaction(txid: str) -> str:
    """
    Summary of a Bitcoin transaction by txid: confirmation status and date, amount, fee and fee
    rate (sat/vB), size and virtual size, number of inputs and outputs, block height and hash.
    """
    return await get_transactions_analyser_client().get_tx_info(txid)


async def get_transaction_flow(txid: str) -> str:
    """
    Where the money of a Bitcoin transaction came from and went: each input and output with its
    amount and address (or script type when there is none), totals, and the network fee.
    """
    return await get_transactions_analyser_client().get_tx_inputs_outputs(txid)


async def get_address_transactions(address: str, limit: int = 10) -> str:
    """
    Most recent transactions of a Bitcoin address, one line each: date, net balance change for
    the address (sats, received minus spent) and txid. `limit`: how many to list, 1 to 50.
    Inspect one with `get_transaction` or `get_transaction_flow`.
    """
    return await get_transactions_analyser_client().get_address_transactions(address, limit)


TOOLS = (
    get_transaction,
    get_transaction_flow,
    get_address_transactions,
)

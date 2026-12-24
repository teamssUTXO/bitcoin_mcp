from bitcoin_mcp.core.blocks import get_blocks_analyser_client


async def get_latest_block() -> str:
    """
    The most recently mined Bitcoin block: height, hash, and when it was mined (UTC and minutes ago).
    """
    return await get_blocks_analyser_client().get_latest_block_summary()


async def get_block_hash(height: int) -> str:
    """
    Hash of the Bitcoin block at a given height (0 is the genesis block).
    """
    return await get_blocks_analyser_client().get_block_by_height(height)


async def get_latest_blocks() -> str:
    """
    The last 10 Bitcoin blocks, one line each (height, time, mining pool, transactions, size, fees),
    plus averages: transactions per block, block size and time between blocks.
    """
    return await get_blocks_analyser_client().get_latest_blocks_info()


TOOLS = (
    get_latest_blocks,
    get_block_hash,
    get_latest_block,
)

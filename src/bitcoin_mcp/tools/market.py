from bitcoin_mcp.core.market import get_market_analyser_client


async def get_bitcoin_price() -> str:
    """
    Current Bitcoin price in USD, one line. For market cap, supply and price history use
    `get_bitcoin_market_data`.
    """
    return await get_market_analyser_client().get_btc_price_usd()


async def get_bitcoin_market_data() -> str:
    """
    Bitcoin market report: price, market cap and rank, supply and fully diluted valuation,
    24h high/low, all-time high and low, price change over 1h, 24h, 7d, 30d, 60d and 1y.
    """
    return await get_market_analyser_client().get_btc_market_data()


async def get_bitcoin_sentiment() -> str:
    """
    Bitcoin market sentiment: CoinGecko community votes (bullish vs bearish) and the Fear & Greed
    Index (0 = extreme fear, 100 = extreme greed) for each of the last 7 days.
    """
    return await get_market_analyser_client().get_market_sentiment()


async def get_crypto_market_overview() -> str:
    """
    Whole crypto market: number of cryptocurrencies and markets, total market cap and volume
    (USD, EUR, BTC, ETH), 24h market cap change, top 5 dominance, ICO counts.
    """
    return await get_market_analyser_client().get_global_cryptomarket_data()


async def get_trending_coins() -> str:
    """
    Top 10 most searched coins on CoinGecko right now, one line each: price, 24h change,
    market cap and rank, 24h volume.
    """
    return await get_market_analyser_client().get_trending_coins()


async def get_trending_categories() -> str:
    """
    Trending crypto categories on CoinGecko: number of coins, market cap and its 24h change,
    24h volume.
    """
    return await get_market_analyser_client().get_trending_categories()


async def get_trending_nfts() -> str:
    """
    Trending NFT collections on CoinGecko: floor price and its 24h change, 24h volume and
    average sale price, native currency.
    """
    return await get_market_analyser_client().get_trending_nfts()


TOOLS = (
    get_bitcoin_price,
    get_bitcoin_market_data,
    get_crypto_market_overview,
    get_bitcoin_sentiment,
    get_trending_coins,
    get_trending_categories,
    get_trending_nfts,
)

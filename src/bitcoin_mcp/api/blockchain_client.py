from typing import Optional
from bitcoin_mcp.api.client import APIClient
from bitcoin_mcp.config import Config

class BlockchainClient(APIClient):
    def __init__(self):
        super().__init__(Config.BLOCKCHAIN_INFO_API_URL)


    # === BITCOIN BLOCKS INFORMATIONS ===

    async def get_latest_block(self) -> Optional[dict]:
        """
        Returns information about the last mined block on the Bitcoin network
        Docs : "https://www.blockchain.com/fr/explorer/api/blockchain_api"
        """
        return await self.get(f"/latestblock")


    # === BITCOIN ADDRESSES INFORMATIONS ===

    async def get_address_info(self, address: str, tx_limit: int) -> Optional[dict]:
        """
        Returns the information for a Bitcoin address (param address in base58 or hash160)
        and its `tx_limit` most recent transactions (0 for none: the response is then tiny)
        Docs : "https://www.blockchain.com/fr/explorer/api/blockchain_api"
        """
        return await self.get(f"/rawaddr/{address}?limit={tx_limit}")


# Singleton instance for the client
_blockchain_instance = None

def get_blockchain_client() -> BlockchainClient:
    """Get or create the Blockchain.com API client singleton instance."""
    global _blockchain_instance
    if _blockchain_instance is None:
        _blockchain_instance = BlockchainClient()
    return _blockchain_instance


async def close_blockchain_client() -> None:
    """Close and clear the Blockchain.com API client singleton instance."""
    global _blockchain_instance
    if _blockchain_instance is not None:
        await _blockchain_instance.close()
        _blockchain_instance = None

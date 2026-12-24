from __future__ import annotations
from dataclasses import dataclass


@dataclass
class DataNetworkState:
    """Network snapshot assembled from several mempool.space endpoints."""
    tip_height: int
    difficulty_adjustment: dict
    hashrate: dict
    reward_stats: dict
    mempool: dict
    prices: dict

    def __post_init__(self):
        self.hashrate_hs: float = self.hashrate.get("currentHashrate", 0)
        self.difficulty: float = self.hashrate.get("currentDifficulty", 0)

        self.avg_block_minutes: float = self.difficulty_adjustment.get("timeAvg", 0) / 60_000  # ms
        self.epoch_progress_pct: float = self.difficulty_adjustment.get("progressPercent", 0)
        self.difficulty_change_pct: float = self.difficulty_adjustment.get("difficultyChange", 0)
        self.retarget_height: int = self.difficulty_adjustment.get("nextRetargetHeight", 0)
        self.retarget_remaining_blocks: int = self.difficulty_adjustment.get("remainingBlocks", 0)
        self.retarget_date_ms: int = self.difficulty_adjustment.get("estimatedRetargetDate", 0)

        # reward-stats sends its numbers as strings; totalReward includes the fees.
        start, end = self.reward_stats.get("startBlock"), self.reward_stats.get("endBlock")
        self.window_blocks: int = int(end) - int(start) + 1 if start is not None and end is not None else 0
        self.window_tx_count: int = int(self.reward_stats.get("totalTx", 0))
        self.window_fees_sats: int = int(self.reward_stats.get("totalFee", 0))
        self.window_reward_sats: int = int(self.reward_stats.get("totalReward", 0))

        self.mempool_tx_count: int = self.mempool.get("count", 0)
        self.mempool_vsize: int = self.mempool.get("vsize", 0)
        self.mempool_fees_sats: int = self.mempool.get("total_fee", 0)

        self.price_usd: float = self.prices.get("USD", 0)

    @classmethod
    def from_data(cls, tip_height: int, difficulty_adjustment: dict, hashrate: dict,
                  reward_stats: dict, mempool: dict, prices: dict) -> DataNetworkState:
        return cls(
            tip_height=tip_height,
            difficulty_adjustment=difficulty_adjustment,
            hashrate=hashrate,
            reward_stats=reward_stats,
            mempool=mempool,
            prices=prices,
        )


@dataclass
class DataNetworkFees:
    data: dict

    def __post_init__(self):
        self.fastest: int = self.data.get("fastestFee", 0)
        self.half_hour: int = self.data.get("halfHourFee", 0)
        self.hour: int = self.data.get("hourFee", 0)
        self.economy: int = self.data.get("economyFee", 0)
        self.minimum: int = self.data.get("minimumFee", 0)

    @classmethod
    def from_data(cls, data: dict) -> DataNetworkFees:
        return cls(
            data = data
        )

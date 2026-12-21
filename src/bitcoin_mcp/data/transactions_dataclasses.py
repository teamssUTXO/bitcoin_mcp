from __future__ import annotations
from dataclasses import dataclass


@dataclass
class DataTransactionInfo:
    data: dict

    def __post_init__(self):
        self.vin: list = self.data.get("vin", [])
        self.vout: list = self.data.get("vout", [])
        self.size: int = self.data.get("size", 0)
        self.weight: int = self.data.get("weight", 0)
        self.fee: int = self.data.get("fee", 0)
        self.status: dict = self.data.get("status", {})

    @classmethod
    def from_data(cls, data: dict) -> DataTransactionInfo:
        return cls(
            data=data
        )


@dataclass
class DataTxInput:
    data: dict

    def __post_init__(self):
        self.prev: dict = self.data.get("prevout", {})

        self.txid: str = self.data.get("txid", "")
        self.vout_index: int = self.data.get("vout_index", 0)
        self.address: str = self.prev.get("scriptpubkey_address", "")
        self.script_type: str = self.prev.get("scriptpubkey_type", "")
        self.value: int = self.prev.get("value", 0)
        self.is_coinbase: bool = self.data.get("is_coinbase", False)

    @classmethod
    def from_data(cls, data: dict) -> DataTxInput:
        return cls(
            data=data
        )


@dataclass
class DataTxOutput:
    data: dict

    def __post_init__(self):
        self.address: str = self.data.get('scriptpubkey_address',"")
        self.script_type: str = self.data.get('scriptpubkey_type', "")
        self.value: int = self.data.get('value',0)

    @classmethod
    def from_data(cls, data: dict) -> DataTxOutput:
        return cls(
            data=data
        )


@dataclass
class DataTxInOut:
    data: dict

    def __post_init__(self):
        self.vin: list = self.data.get('vin')
        self.vout: list = self.data.get('vout')


    @classmethod
    def from_data(cls, data: dict) -> DataTxInOut:
        return cls(
            data=data
        )


@dataclass
class DataTransactionsAddress:
    data: dict

    def __post_init__(self):
        self.txs: list = self.data.get("txs", [])
        self.n_tx: int = self.data.get("n_tx", len(self.txs))

    @classmethod
    def from_data(cls, data: dict) -> DataTransactionsAddress:
        return cls(
            data=data,
        )

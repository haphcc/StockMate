"""Owner: TV4 - LB. Quotes and daily candles from the DEMO database."""

from datetime import date, datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_serializer

from app.schemas.common import Money


class StockResponse(BaseModel):
    stock_id: int
    stock_symbol: str
    company_name: str
    exchange: str
    industry: str | None
    current_price: Money
    reference_price: Money
    ceiling_price: Money
    floor_price: Money
    price_change: Money
    change_percent: Money | None
    price_state: Literal["CEILING", "FLOOR", "REFERENCE", "UP", "DOWN"]
    total_volume: int
    status: str
    updated_at: datetime
    data_source: Literal["DEMO", "LIVE"] = "DEMO"
    is_stale: bool = True

    @field_serializer("updated_at")
    def utc_timestamp(self, value: datetime) -> str:
        return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


class CandleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    recorded_date: date
    open_price: Money
    close_price: Money
    highest_price: Money
    lowest_price: Money
    trading_volume: int


class MarketIndexItem(BaseModel):
    index_id: str
    exchange: str
    index_value: Money
    prev_index_value: Money
    change: Money
    change_percent: Money
    total_volume: int
    total_value: Money
    buy_foreign_qty: int
    sell_foreign_qty: int
    ceiling: int
    advances: int
    nochanges: int
    declines: int
    floor: int


class MarketBreadthResponse(BaseModel):
    ceiling: int
    advances: int
    nochanges: int
    declines: int
    floor: int


class MarketOverviewResponse(BaseModel):
    indices: list[MarketIndexItem]
    breadth: MarketBreadthResponse
    data_source: Literal["DEMO", "LIVE"] = "LIVE"
    updated_at: datetime

    @field_serializer("updated_at")
    def utc_timestamp(self, value: datetime) -> str:
        return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


class OrderBookLevel(BaseModel):
    price: Money
    volume: int


class StockOrderBookResponse(BaseModel):
    stock_symbol: str
    bids: list[OrderBookLevel]
    asks: list[OrderBookLevel]
    data_source: Literal["DEMO", "LIVE"] = "LIVE"
    updated_at: datetime

    @field_serializer("updated_at")
    def utc_timestamp(self, value: datetime) -> str:
        return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")

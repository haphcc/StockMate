"""Owner: TV4 - LB. Idempotent watchlist operations scoped to the JWT customer."""

import logging
from typing import Literal

from fastapi import APIRouter, Query, Response

from app.api.deps import CurrentUserDep, DbDep
from app.api.v1.endpoints.market import Symbol
from app.crud import watchlist
from app.crud.market import find_stock
from app.schemas.watchlist import WatchlistRequest, WatchlistResponse
from app.services.market_service import require_stock, stock_response
from app.services.realtime_market import (
    fetch_live_quotes_by_exchange,
    fetch_live_stock_quote,
    sync_stock_with_live_data,
)

logger = logging.getLogger(__name__)
router = APIRouter()


def response(
    entry,
    *,
    data_source: Literal["DEMO", "LIVE"] = "DEMO",
    is_stale: bool = True,
) -> WatchlistResponse:
    return WatchlistResponse(
        watchlist_id=entry.watchlist_id,
        stock=stock_response(entry.stock, data_source=data_source, is_stale=is_stale),
    )


@router.get("", response_model=list[WatchlistResponse])
def get_watchlist(
    user: CurrentUserDep,
    db: DbDep,
    live: bool = Query(False, description="Fetch and sync real-time quotes for watchlist stocks"),
) -> list[WatchlistResponse]:
    entries = watchlist.entries(db, user.customer_id)
    if not live or not entries:
        return [response(entry) for entry in entries]

    exchanges = {entry.stock.exchange for entry in entries if entry.stock.exchange}
    batch_quotes = fetch_live_quotes_by_exchange(exchanges)
    items: list[WatchlistResponse] = []
    updated_any = False
    for entry in entries:
        live_quote = batch_quotes.get(entry.stock.stock_symbol)
        if live_quote is None and len(entries) <= 5:
            live_quote = fetch_live_stock_quote(entry.stock.stock_symbol)
        if live_quote:
            sync_stock_with_live_data(db, entry.stock, live_quote, commit=False)
            updated_any = True
            items.append(response(entry, data_source="LIVE", is_stale=False))
        else:
            items.append(response(entry))

    if updated_any:
        try:
            db.commit()
        except Exception as exc:
            logger.debug("Failed to commit live watchlist quotes: %s", exc)
            db.rollback()
    return items


@router.post("", response_model=WatchlistResponse, status_code=201)
def add_watchlist(request: WatchlistRequest, user: CurrentUserDep, db: DbDep) -> WatchlistResponse:
    stock = require_stock(db, request.stock_symbol)
    return response(watchlist.add_entry(db, user.customer_id, stock.stock_id))


@router.delete("/{symbol}", status_code=204)
def delete_watchlist(symbol: Symbol, user: CurrentUserDep, db: DbDep) -> Response:
    stock = find_stock(db, symbol)
    if stock is not None:
        watchlist.remove_entries(db, user.customer_id, stock.stock_id)
    return Response(status_code=204)

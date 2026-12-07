"""Bổ sung các ca kiểm thử tích hợp PostgreSQL theo đặc tả Chương 2 (Mục 2.3)."""

import hashlib
import hmac
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal
from threading import Barrier
from unittest.mock import patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.config import settings
from app.main import app
from app.models.customer import Customer
from app.models.investment_account import InvestmentAccount
from app.models.portfolio import Portfolio
from app.models.settlement import ShareSettlement
from app.models.stock import Stock
from app.models.stock_order import StockOrder
from app.models.transaction import Transaction
from app.services import order_service
from app.services.matching_service import match_all_pending_orders, match_order
from app.services.settlement_service import process_share_settlements

pytestmark = pytest.mark.integration


def _payos_signature(data: dict[str, object]) -> str:
    sorted_parts = [f"{k}={data[k]}" for k in sorted(data.keys())]
    return hmac.new(
        settings.PAYOS_CHECKSUM_KEY.encode("utf-8"),
        "&".join(sorted_parts).encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def test_it_auth_10_google_login_locked_user_rejected_postgres(cp_client, pg_engine):
    """IT-AUTH-10: Từ chối đăng nhập Google Sign-In đối với tài khoản đang bị LOCKED."""
    reg = cp_client.post(
        "/api/auth/register",
        json={
            "full_name": "Locked Google User",
            "email": "locked.google@example.com",
            "phone_number": "0909888777",
            "password": "Matkhau@123",
        },
    )
    assert reg.status_code == 201
    customer_id = reg.json()["user"]["customer_id"]

    with Session(pg_engine) as db:
        db.get(Customer, customer_id).status = "LOCKED"
        db.commit()

    with patch(
        "app.services.google_auth_service.verify_google_id_token",
        return_value={
            "sub": "google-sub-locked-999",
            "email": "locked.google@example.com",
            "email_verified": True,
        },
    ):
        resp = cp_client.post("/api/auth/google", json={"id_token": "dummy.google.token"})

    assert resp.status_code == 403
    assert resp.json()["error"]["code"] == "ACCOUNT_INACTIVE"


def test_it_ord_02_pending_buy_matched_by_worker_refunds_price_diff(
    cp_client, cp_user, add_stock, pg_engine
):
    """IT-ORD-02: Lệnh BUY PENDING được worker khớp khi giá giảm và hoàn tiền chênh lệch."""
    _, account_id, headers = cp_user
    stock_id = add_stock(
        current_price="105000.00",
        floor_price="90000.00",
        ceiling_price="115000.00",
    )

    place_res = cp_client.post(
        f"/api/accounts/{account_id}/orders",
        headers=headers,
        json={
            "client_order_id": str(uuid4()),
            "stock_symbol": "FPT",
            "order_type": "BUY",
            "order_kind": "LO",
            "quantity": 100,
            "order_price": "100000.00",
        },
    )
    assert place_res.status_code == 201
    order_data = place_res.json()
    assert order_data["status"] == "PENDING"

    mid_assets = cp_client.get(f"/api/accounts/{account_id}/assets", headers=headers).json()
    assert mid_assets["cash_balance"] == "989985000.00"
    assert mid_assets["blocked_balance"] == "10015000.00"

    with Session(pg_engine) as db:
        db.get(Stock, stock_id).current_price = Decimal("99000.00")
        db.commit()
        txns = match_all_pending_orders(db, stock_id=stock_id)
        assert len(txns) == 1

    final_assets = cp_client.get(f"/api/accounts/{account_id}/assets", headers=headers).json()
    assert final_assets["blocked_balance"] == "0.00"
    assert final_assets["cash_balance"] == "990085150.00"

    holdings = cp_client.get(f"/api/accounts/{account_id}/portfolio", headers=headers).json()
    assert len(holdings) == 1
    assert holdings[0]["pending_quantity"] == 100

    orders = cp_client.get(f"/api/accounts/{account_id}/orders", headers=headers).json()["items"]
    assert orders[0]["status"] == "COMPLETED"
    notifs = cp_client.get("/api/notifications", headers=headers).json()["items"]
    assert any("Khớp lệnh BUY FPT" in n["title"] for n in notifs)


def test_it_ord_05_http_idempotency_same_and_conflicting_payload(cp_client, cp_user, add_stock):
    """IT-ORD-05: Idempotency qua HTTP API với cùng UUID (cùng payload vs khác payload)."""
    _, account_id, headers = cp_user
    add_stock(current_price="105000.00", floor_price="90000.00", ceiling_price="115000.00")
    uid = str(uuid4())
    payload = {
        "client_order_id": uid,
        "stock_symbol": "FPT",
        "order_type": "BUY",
        "order_kind": "LO",
        "quantity": 100,
        "order_price": "100000.00",
    }

    first = cp_client.post(f"/api/accounts/{account_id}/orders", headers=headers, json=payload)
    second = cp_client.post(f"/api/accounts/{account_id}/orders", headers=headers, json=payload)
    assert first.status_code == 201 and second.status_code == 201
    assert first.json()["order_id"] == second.json()["order_id"]

    assets = cp_client.get(f"/api/accounts/{account_id}/assets", headers=headers).json()
    assert assets["blocked_balance"] == "10015000.00"

    conflict = cp_client.post(
        f"/api/accounts/{account_id}/orders",
        headers=headers,
        json=payload | {"quantity": 200},
    )
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"


def test_it_ord_06_concurrent_buy_orders_row_locking(cp_client, cp_user, add_stock, pg_engine):
    """IT-ORD-06: Hai lệnh BUY cạnh tranh cùng số dư tiền mặt được khóa dòng an toàn."""
    _, account_id, headers = cp_user
    add_stock(current_price="105000.00", floor_price="90000.00", ceiling_price="115000.00")
    with Session(pg_engine) as db:
        db.get(InvestmentAccount, account_id).cash_balance = Decimal("15000000.00")
        db.commit()

    barrier = Barrier(2, timeout=10)

    def send_buy(_):
        def local_db():
            with Session(pg_engine) as s:
                yield s

        app.dependency_overrides[get_db] = local_db
        with TestClient(app) as local_client:
            barrier.wait()
            return local_client.post(
                f"/api/accounts/{account_id}/orders",
                headers=headers,
                json={
                    "client_order_id": str(uuid4()),
                    "stock_symbol": "FPT",
                    "order_type": "BUY",
                    "order_kind": "LO",
                    "quantity": 100,
                    "order_price": "100000.00",
                },
            )

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(send_buy, range(2)))

    codes = sorted(r.status_code for r in responses)
    assert codes == [201, 409]
    rejected = next(r for r in responses if r.status_code == 409)
    assert rejected.json()["error"]["code"] == "INSUFFICIENT_CASH"

    with Session(pg_engine) as db:
        acc = db.get(InvestmentAccount, account_id)
        assert acc.cash_balance == Decimal("4985000.00")
        assert acc.blocked_balance == Decimal("10015000.00")


def test_it_ord_07_rejects_cancelling_completed_order(cp_client, cp_user, add_stock):
    """IT-ORD-07: Từ chối hủy lệnh đã ở trạng thái COMPLETED (409 ORDER_NOT_CANCELLABLE)."""
    _, account_id, headers = cp_user
    add_stock(current_price="99000.00", floor_price="90000.00", ceiling_price="115000.00")

    order_res = cp_client.post(
        f"/api/accounts/{account_id}/orders",
        headers=headers,
        json={
            "client_order_id": str(uuid4()),
            "stock_symbol": "FPT",
            "order_type": "BUY",
            "order_kind": "LO",
            "quantity": 100,
            "order_price": "100000.00",
        },
    )
    assert order_res.status_code == 201
    order_id = order_res.json()["order_id"]
    assert order_res.json()["status"] == "COMPLETED"

    before = cp_client.get(f"/api/accounts/{account_id}/assets", headers=headers).json()
    cancel_res = cp_client.delete(f"/api/orders/{order_id}", headers=headers)
    assert cancel_res.status_code == 409
    assert cancel_res.json()["error"]["code"] == "ORDER_NOT_CANCELLABLE"
    after = cp_client.get(f"/api/accounts/{account_id}/assets", headers=headers).json()
    assert after == before


def test_it_ord_08_concurrent_match_worker_and_cancel_order(
    cp_client, cp_user, add_stock, pg_engine
):
    """IT-ORD-08: Worker khớp lệnh chạy đồng thời với API Hủy lệnh trên cùng 1 lệnh PENDING."""
    customer_id, account_id, headers = cp_user
    stock_id = add_stock(
        current_price="105000.00",
        floor_price="90000.00",
        ceiling_price="115000.00",
    )

    order_res = cp_client.post(
        f"/api/accounts/{account_id}/orders",
        headers=headers,
        json={
            "client_order_id": str(uuid4()),
            "stock_symbol": "FPT",
            "order_type": "BUY",
            "order_kind": "LO",
            "quantity": 100,
            "order_price": "100000.00",
        },
    )
    assert order_res.status_code == 201
    order_id = order_res.json()["order_id"]

    with Session(pg_engine) as db:
        db.get(Stock, stock_id).current_price = Decimal("99000.00")
        db.commit()

    barrier = Barrier(2, timeout=10)

    def run_matcher():
        with Session(pg_engine) as db:
            order = db.get(StockOrder, order_id)
            barrier.wait()
            try:
                match_order(db, order)
                return "matched_ok"
            except Exception as exc:  # noqa: BLE001
                db.rollback()
                return f"matcher_err:{type(exc).__name__}"

    def run_cancel():
        with Session(pg_engine) as db:
            customer = db.get(Customer, customer_id)
            barrier.wait()
            try:
                order_service.cancel_order(db, customer, order_id)
                return "cancelled_ok"
            except Exception as exc:  # noqa: BLE001
                db.rollback()
                return f"cancel_err:{type(exc).__name__}"

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(run_matcher)
        f2 = pool.submit(run_cancel)
        r1, r2 = f1.result(), f2.result()

    with Session(pg_engine) as db:
        final_order = db.get(StockOrder, order_id)
        acc = db.get(InvestmentAccount, account_id)
        tx_count = db.scalar(
            select(func.count()).select_from(Transaction).where(Transaction.order_id == order_id)
        )
        portfolio = db.scalar(select(Portfolio).where(Portfolio.account_id == account_id))

        assert final_order.status in {"COMPLETED", "CANCELLED"}, (r1, r2)
        assert acc.blocked_balance == Decimal("0.00"), (r1, r2)
        if final_order.status == "CANCELLED":
            assert tx_count == 0, f"Lệch trạng thái: CANCELLED nhưng vẫn có {tx_count} GD"
            assert portfolio is None
            assert acc.cash_balance == Decimal("1000000000.00")
        else:
            assert tx_count == 1
            assert portfolio is not None and portfolio.quantity == 100
            assert acc.cash_balance == Decimal("990085150.00")


def test_it_ord_09_rollback_on_notification_failure(
    cp_client, cp_user, add_stock, pg_engine, monkeypatch
):
    """IT-ORD-09: Rollback toàn bộ lệnh, phong tỏa và danh mục khi lỗi ghi thông báo."""
    _, account_id, headers = cp_user
    add_stock(current_price="99000.00", floor_price="90000.00", ceiling_price="115000.00")

    def fail_notification(**_):
        raise RuntimeError("injected notification failure")

    monkeypatch.setattr(order_service, "send_notification", fail_notification)

    with pytest.raises(RuntimeError, match="injected notification failure"):
        cp_client.post(
            f"/api/accounts/{account_id}/orders",
            headers=headers,
            json={
                "client_order_id": str(uuid4()),
                "stock_symbol": "FPT",
                "order_type": "BUY",
                "order_kind": "LO",
                "quantity": 100,
                "order_price": "100000.00",
            },
        )

    with Session(pg_engine) as db:
        assert db.scalar(select(func.count()).select_from(StockOrder)) == 0
        assert db.scalar(select(func.count()).select_from(Portfolio)) == 0
        acc = db.get(InvestmentAccount, account_id)
        assert acc.cash_balance == Decimal("1000000000.00")
        assert acc.blocked_balance == Decimal("0.00")


def test_it_ord_10_rejects_sell_when_shares_pending_t_plus_2(cp_client, cp_user, add_stock):
    """IT-ORD-10: Từ chối đặt lệnh SELL khi cổ phiếu đang chờ về T+2 (available_quantity = 0)."""
    _, account_id, headers = cp_user
    add_stock(current_price="99000.00", floor_price="90000.00", ceiling_price="115000.00")

    buy_res = cp_client.post(
        f"/api/accounts/{account_id}/orders",
        headers=headers,
        json={
            "client_order_id": str(uuid4()),
            "stock_symbol": "FPT",
            "order_type": "BUY",
            "order_kind": "LO",
            "quantity": 100,
            "order_price": "100000.00",
        },
    )
    assert buy_res.status_code == 201 and buy_res.json()["status"] == "COMPLETED"

    sell_res = cp_client.post(
        f"/api/accounts/{account_id}/orders",
        headers=headers,
        json={
            "client_order_id": str(uuid4()),
            "stock_symbol": "FPT",
            "order_type": "SELL",
            "order_kind": "LO",
            "quantity": 100,
            "order_price": "100000.00",
        },
    )
    assert sell_res.status_code == 409
    assert sell_res.json()["error"]["code"] == "INSUFFICIENT_SHARES"

    orders = cp_client.get(f"/api/accounts/{account_id}/orders", headers=headers).json()["items"]
    assert len(orders) == 1


def test_it_set_01_multi_batch_t_plus_2_preserves_blocked_sell(
    cp_client, cp_user, add_stock, pg_engine
):
    """IT-SET-01: Giải phóng đúng đợt T+2 (D1 trước D2), giữ nguyên cổ phiếu blocked SELL."""
    _, account_id, headers = cp_user
    stock_id = add_stock(
        current_price="100000.00",
        reference_price="100000.00",
        floor_price="93000.00",
        ceiling_price="107000.00",
    )
    d1 = date(2026, 11, 2)
    d2 = date(2026, 11, 3)

    with Session(pg_engine) as db:
        # Cấp sẵn 100 CP khả dụng để đặt lệnh SELL PENDING (khóa 100 CP vào blocked_quantity)
        db.add(
            Portfolio(
                account_id=account_id,
                stock_id=stock_id,
                quantity=100,
                available_quantity=100,
                blocked_quantity=0,
                average_price=Decimal("100000.00"),
            )
        )
        db.commit()

    sell_pending = cp_client.post(
        f"/api/accounts/{account_id}/orders",
        headers=headers,
        json={
            "client_order_id": str(uuid4()),
            "stock_symbol": "FPT",
            "order_type": "SELL",
            "order_kind": "LO",
            "quantity": 100,
            "order_price": "105000.00",
        },
    )
    assert sell_pending.status_code == 201 and sell_pending.json()["status"] == "PENDING"

    # Mua 2 đợt T+2: đợt 1 (100 CP) và đợt 2 (200 CP)
    buy1 = cp_client.post(
        f"/api/accounts/{account_id}/orders",
        headers=headers,
        json={
            "client_order_id": str(uuid4()),
            "stock_symbol": "FPT",
            "order_type": "BUY",
            "order_kind": "LO",
            "quantity": 100,
            "order_price": "100000.00",
        },
    )
    buy2 = cp_client.post(
        f"/api/accounts/{account_id}/orders",
        headers=headers,
        json={
            "client_order_id": str(uuid4()),
            "stock_symbol": "FPT",
            "order_type": "BUY",
            "order_kind": "LO",
            "quantity": 200,
            "order_price": "100000.00",
        },
    )
    assert buy1.status_code == 201 and buy2.status_code == 201

    with Session(pg_engine) as db:
        lots = db.scalars(
            select(ShareSettlement).order_by(ShareSettlement.settlement_id.asc())
        ).all()
        assert len(lots) == 2
        lots[0].settlement_date = d1
        lots[1].settlement_date = d2
        db.commit()

    with Session(pg_engine) as db:
        # Chạy settlement đúng ngày D1
        settled_1 = process_share_settlements(db, as_of_date=d1)
        assert len(settled_1) == 1 and settled_1[0].quantity == 100

        # Chạy lại lần 2 cùng ngày D1 -> idempotent
        settled_repeat = process_share_settlements(db, as_of_date=d1)
        assert len(settled_repeat) == 0

        port = db.scalar(
            select(Portfolio).where(
                Portfolio.account_id == account_id, Portfolio.stock_id == stock_id
            )
        )
        assert port.quantity == 400
        assert port.available_quantity == 100
        assert port.blocked_quantity == 100

        lots = db.scalars(
            select(ShareSettlement).order_by(ShareSettlement.settlement_id.asc())
        ).all()
        assert lots[0].status == "SETTLED"
        assert lots[1].status == "PENDING"


def test_it_pay_01_payos_webhook_http_credits_once_and_rejects_bad_sig(
    cp_client, cp_user, pg_engine
):
    """IT-PAY-01: Xử lý Webhook payOS qua HTTP API cộng số dư, idempotent và chặn sai chữ ký."""
    _, account_id, headers = cp_user
    order_code = int(f"{account_id}0000000001")
    data = {
        "orderCode": order_code,
        "amount": 5000000,
        "description": f"NAP {account_id}",
    }
    valid_payload = {
        "code": "00",
        "desc": "success",
        "data": data,
        "signature": _payos_signature(data),
    }

    res1 = cp_client.post("/api/payments/payos/webhook", json=valid_payload)
    assert res1.status_code == 200 and res1.json()["success"] is True

    assets1 = cp_client.get(f"/api/accounts/{account_id}/assets", headers=headers).json()
    assert assets1["cash_balance"] == "1005000000.00"

    # Gửi lặp lại cùng orderCode -> idempotent, không cộng thêm
    res2 = cp_client.post("/api/payments/payos/webhook", json=valid_payload)
    assert res2.status_code == 200 and res2.json()["success"] is True
    assert "Idempotent" in res2.json()["message"]

    assets2 = cp_client.get(f"/api/accounts/{account_id}/assets", headers=headers).json()
    assert assets2["cash_balance"] == "1005000000.00"

    # Gửi sai chữ ký -> bị từ chối (422) và không đổi số dư
    bad_payload = {
        "code": "00",
        "desc": "success",
        "data": {
            "orderCode": order_code + 1,
            "amount": 5000000,
            "description": f"NAP {account_id}",
        },
        "signature": "invalid_hmac_signature",
    }
    bad_res = cp_client.post("/api/payments/payos/webhook", json=bad_payload)
    assert bad_res.status_code == 422
    assert bad_res.json()["error"]["code"] == "VALIDATION_ERROR"

    with Session(pg_engine) as db:
        assert db.get(InvestmentAccount, account_id).cash_balance == Decimal("1005000000.00")


def test_it_ord_11_trigger_recalculates_average_price_on_additional_buy(
    cp_client, cp_user, add_stock, pg_engine
):
    """Kiểm chứng trigger fn_apply_transaction tính lại giá vốn bình quân khi mua thêm."""
    _, account_id, headers = cp_user
    stock_id = add_stock(
        current_price="20000.00",
        reference_price="21000.00",
    )

    buy1 = cp_client.post(
        f"/api/accounts/{account_id}/orders",
        headers=headers,
        json={
            "client_order_id": str(uuid4()),
            "stock_symbol": "FPT",
            "order_type": "BUY",
            "order_kind": "LO",
            "quantity": 100,
            "order_price": "20000.00",
        },
    )
    assert buy1.status_code == 201 and buy1.json()["status"] == "COMPLETED"

    with Session(pg_engine) as db:
        db.get(Stock, stock_id).current_price = Decimal("22000.00")
        db.commit()

    buy2 = cp_client.post(
        f"/api/accounts/{account_id}/orders",
        headers=headers,
        json={
            "client_order_id": str(uuid4()),
            "stock_symbol": "FPT",
            "order_type": "BUY",
            "order_kind": "LO",
            "quantity": 100,
            "order_price": "22000.00",
        },
    )
    assert buy2.status_code == 201 and buy2.json()["status"] == "COMPLETED"

    holdings = cp_client.get(f"/api/accounts/{account_id}/portfolio", headers=headers).json()
    assert len(holdings) == 1
    assert holdings[0]["quantity"] == 200
    assert holdings[0]["average_price"] == "21000.00"


def test_it_env_01_health_ready_bad_postgres_url_hides_credentials(cp_client):
    """IT-ENV-01: /health/ready trả 503 khi mất kết nối PostgreSQL và không lộ mật khẩu."""
    from sqlalchemy import create_engine

    bad_engine = create_engine(
        "postgresql+psycopg://postgres:SuperSecretPass99@127.0.0.1:59999/stockmate",
        connect_args={"connect_timeout": 1},
    )

    def broken_db():
        with Session(bad_engine) as db:
            yield db

    app.dependency_overrides[get_db] = broken_db
    try:
        assert cp_client.get("/health/live").status_code == 200
        res = cp_client.get("/health/ready")
        assert res.status_code == 503
        assert res.json()["error"]["code"] == "DATABASE_UNAVAILABLE"
        assert "SuperSecretPass99" not in res.text
    finally:
        bad_engine.dispose()
        app.dependency_overrides.pop(get_db, None)

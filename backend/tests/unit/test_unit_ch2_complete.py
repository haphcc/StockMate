"""Bổ sung các ca kiểm thử đơn vị theo đặc tả Chương 2 (Mục 2.2) để tổng hợp Mục 3.2.1."""

import uuid
from decimal import Decimal
from unittest.mock import MagicMock

import pytest
from pydantic import ValidationError

from app.core.errors import AppException, ConflictException, ValidationException
from app.core.security import get_password_hash
from app.models.customer import Customer
from app.models.investment_account import InvestmentAccount
from app.models.stock import Stock
from app.schemas.auth import ChangePasswordRequest
from app.schemas.common import decimal_string
from app.schemas.trading import CreateOrderRequest
from app.services import auth_service
from app.services.order_service import place_order, validate_order_rules


def _sample_stock(**overrides) -> Stock:
    defaults = {
        "stock_symbol": "TEST",
        "exchange": "HOSE",
        "status": "ACTIVE",
        "floor_price": Decimal("90000.00"),
        "ceiling_price": Decimal("110000.00"),
        "current_price": Decimal("100000.00"),
    }
    defaults.update(overrides)
    return Stock(**defaults)


def _sample_order_req(**overrides) -> CreateOrderRequest:
    defaults = {
        "client_order_id": uuid.uuid4(),
        "stock_symbol": "TEST",
        "order_type": "BUY",
        "order_kind": "LO",
        "quantity": 100,
        "order_price": Decimal("100000.00"),
    }
    defaults.update(overrides)
    return CreateOrderRequest(**defaults)


def test_ut_auth_09_change_password_rejects_same_as_old_password():
    """UT-AUTH-09: Truyền mật khẩu mới trùng mật khẩu cũ phải bị từ chối."""
    with pytest.raises((ValidationError, ValidationException)):
        req = ChangePasswordRequest(old_password="Matkhau@123", new_password="Matkhau@123")
        db = MagicMock()
        customer = Customer(
            customer_id=1,
            full_name="Demo User",
            email="demo@example.com",
            phone_number="0901234567",
            password_hash=get_password_hash("Matkhau@123"),
            role="CUSTOMER",
            status="ACTIVE",
            auth_provider="LOCAL",
        )
        auth_service.change_password(db, customer, req)


def test_ut_ord_02_rejects_zero_and_non_lot_quantity():
    """UT-ORD-02: Từ chối khối lượng bằng 0 và không phải bội số của 100."""
    with pytest.raises(ValidationError):
        _sample_order_req(quantity=0)

    stock = _sample_stock()
    req_odd = _sample_order_req(quantity=150)
    with pytest.raises(ValidationException) as exc:
        validate_order_rules(stock, req_odd)
    assert "bội số của 100" in str(exc.value.detail)


def test_ut_ord_03_rejects_below_floor_and_above_ceiling():
    """UT-ORD-03: Từ chối giá đặt lệnh dưới giá sàn và vượt giá trần."""
    stock = _sample_stock()

    with pytest.raises(ValidationException) as exc_floor:
        validate_order_rules(stock, _sample_order_req(order_price=Decimal("89000.00")))
    assert "biên độ trần/sàn" in str(exc_floor.value.detail)

    with pytest.raises(ValidationException) as exc_ceiling:
        validate_order_rules(stock, _sample_order_req(order_price=Decimal("115000.00")))
    assert "biên độ trần/sàn" in str(exc_ceiling.value.detail)


def test_ut_ord_05a_rejects_non_lo_order_kind():
    """UT-ORD-05 (nhánh loại lệnh): Từ chối loại lệnh ngoài MVP (MP)."""
    with pytest.raises(ValidationError):
        CreateOrderRequest(
            client_order_id=uuid.uuid4(),
            stock_symbol="TEST",
            order_type="BUY",
            order_kind="MP",
            quantity=100,
            order_price=Decimal("100000.00"),
        )

    stock = _sample_stock()
    bypassed_req = CreateOrderRequest.model_construct(
        client_order_id=uuid.uuid4(),
        stock_symbol="TEST",
        order_type="BUY",
        order_kind="MP",
        quantity=100,
        order_price=Decimal("100000.00"),
    )
    with pytest.raises(ValidationException) as exc:
        validate_order_rules(stock, bypassed_req)
    assert exc.value.detail["error"]["code"] == "UNSUPPORTED_ORDER_KIND"


def test_ut_ord_05b_rejects_margin_account(monkeypatch):
    """UT-ORD-05 (nhánh tài khoản): Từ chối đặt lệnh trên tài khoản MARGIN (chỉ cho phép CASH)."""
    customer = Customer(
        customer_id=1,
        full_name="Demo",
        email="demo@example.com",
        phone_number="0901234567",
        password_hash="hash",
        role="CUSTOMER",
        status="ACTIVE",
    )
    margin_account = InvestmentAccount(
        account_id=10,
        customer_id=1,
        account_number="068M000010",
        account_type="MARGIN",
        cash_balance=Decimal("1000000000.00"),
        blocked_balance=Decimal("0.00"),
        status="ACTIVE",
    )
    stock = _sample_stock(
        stock_id=1,
        current_price=Decimal("105000.00"),
        ceiling_price=Decimal("120000.00"),
    )

    db = MagicMock()
    account_query = MagicMock()
    account_query.filter.return_value.first.return_value = margin_account
    account_query.filter.return_value.with_for_update.return_value.first.return_value = (
        margin_account
    )

    stock_query = MagicMock()
    stock_query.filter.return_value.with_for_update.return_value.first.return_value = stock

    def query_side_effect(model):
        name = model.__name__
        if name == "InvestmentAccount":
            return account_query
        if name == "Stock":
            return stock_query
        return MagicMock()

    db.query.side_effect = query_side_effect
    monkeypatch.setattr("app.services.order_service.get_order_by_client_id", lambda *_: None)
    monkeypatch.setattr("app.services.order_service.send_notification", lambda **_: None)
    monkeypatch.setattr("app.services.order_service.match_order", lambda *_: None)

    with pytest.raises((ValidationException, ConflictException)):
        place_order(db=db, customer=customer, account_id=10, req=_sample_order_req())


def test_ut_ord_09_rejects_non_active_stock():
    """UT-ORD-09: Từ chối đặt lệnh đối với cổ phiếu không ở trạng thái ACTIVE (SUSPENDED)."""
    suspended_stock = _sample_stock(status="SUSPENDED")
    req = _sample_order_req(quantity=100, order_price=Decimal("100000.00"))
    with pytest.raises(AppException) as exc:
        validate_order_rules(suspended_stock, req)
    assert exc.value.detail["error"]["code"] == "STOCK_INACTIVE"


def test_ut_ord_10_accepts_exact_floor_and_ceiling_prices():
    """UT-ORD-10: Chấp nhận đặt lệnh tại đúng giá sàn (90.000) và đúng giá trần (110.000)."""
    stock = _sample_stock(
        floor_price=Decimal("90000.00"),
        ceiling_price=Decimal("110000.00"),
        current_price=Decimal("100000.00"),
    )
    validate_order_rules(stock, _sample_order_req(order_price=Decimal("90000.00")))
    validate_order_rules(stock, _sample_order_req(order_price=Decimal("110000.00")))


@pytest.mark.skip(
    reason=(
        "Logic tính average_price khi mua thêm được cài đặt trong PostgreSQL trigger "
        "fn_apply_transaction (migration 0005), không có hàm unit Python độc lập; "
        "kiểm chứng ở mức Tích hợp."
    )
)
def test_ut_ord_11_recalculates_average_price_on_additional_buy():
    """UT-ORD-11: Tính lại giá vốn bình quân khi mua thêm cổ phiếu mới."""


def test_ut_ord_12_serializes_decimal_half_up_inputs():
    """UT-ORD-12: Tuần tự hóa Decimal thành chuỗi 2 chữ số thập phân theo chuẩn HALF_UP."""
    assert decimal_string(Decimal("1000000")) == "1000000.00"
    assert decimal_string(Decimal("1234.567")) == "1234.57"

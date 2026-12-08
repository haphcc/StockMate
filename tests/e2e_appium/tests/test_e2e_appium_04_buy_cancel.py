"""E2E-APPIUM-04: Luồng Đặt mua & Hủy lệnh LO (ST-ORD-01, ST-ORD-02, ST-ORD-05, ST-ORD-07)."""

from tests.e2e_appium.pages.auth_pages import LoginPage
from tests.e2e_appium.pages.base_page import BasePage
from tests.e2e_appium.pages.home_pages import HomeNav
from tests.e2e_appium.pages.trading_pages import OrderBookPage, PlaceOrderPage


def test_st_ord_buy_pending_validation_and_cancel(fresh_app, api_helper):
    """ST-ORD-01, ST-ORD-02, ST-ORD-05, ST-ORD-07."""
    login = LoginPage(fresh_app)
    assert login.is_loaded()
    login.login("bich.tran@gmail.com", "Matkhau@123")

    tokens = api_helper.login("bich.tran@gmail.com", "Matkhau@123")
    acc = api_helper.accounts(tokens["access_token"])[0]
    before_cash = float(
        api_helper.assets(tokens["access_token"], acc["account_id"])["cash_balance"]
    )

    nav = HomeNav(fresh_app)
    assert nav.exists(HomeNav.TAB_TRADE, timeout=20)
    nav.open_trade()

    order_page = PlaceOrderPage(fresh_app)
    order_page.choose_buy()

    # ST-ORD-05: Nhập sai bội số 100 -> UI cảnh báo (giá trong biên độ FPT 43.95..50.5)
    order_page.set_price_and_quantity("46.0", "150")
    assert order_page.wait_any_text_or_desc(
        "bội số", timeout=6
    ) or order_page.wait_any_text_or_desc("multiple of 100", timeout=4)

    # ST-ORD-07: Nhập sai bước giá HOSE (10k..49.95k bước 50đ -> 46.02 không chia hết cho 0.05)
    order_page.set_price_and_quantity("46.02", "100")
    assert order_page.wait_any_text_or_desc(
        "Bước giá", timeout=6
    ) or order_page.wait_any_text_or_desc("Tick size", timeout=4)

    # ST-ORD-01: Đặt BUY LO hợp lệ (45.0 < giá khớp 48.35 -> PENDING) -> kiểm tra phong tỏa
    order_page.set_price_and_quantity("45.0", "100")
    order_page.submit_order()

    if order_page.exists(BasePage.by_acc_id("Xem sổ lệnh"), timeout=3):
        order_page.click(BasePage.by_acc_id("Xem sổ lệnh"))
    elif order_page.exists(HomeNav.TAB_ORDERS, timeout=6):
        nav.open_orders()
    else:
        fresh_app.back()
        nav.open_orders()
    book = OrderBookPage(fresh_app)
    assert book.exists(OrderBookPage.CANCEL_BTN, timeout=10)
    mid_assets = api_helper.assets(tokens["access_token"], acc["account_id"])
    assert float(mid_assets["blocked_balance"]) >= 4500000.0

    # ST-ORD-02: Hủy lệnh PENDING trên Sổ lệnh -> hoàn trả tiền phong tỏa
    book.cancel_first_pending()
    after_assets = api_helper.assets(tokens["access_token"], acc["account_id"])
    assert float(after_assets["cash_balance"]) == before_cash

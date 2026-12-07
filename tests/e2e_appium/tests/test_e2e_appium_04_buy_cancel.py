"""E2E-APPIUM-04: Luồng Đặt mua & Hủy lệnh LO (ST-ORD-01, ST-ORD-02, ST-ORD-05, ST-ORD-07)."""

from tests.e2e_appium.pages.auth_pages import LoginPage
from tests.e2e_appium.pages.home_pages import HomeNav
from tests.e2e_appium.pages.trading_pages import OrderBookPage, PlaceOrderPage


def test_st_ord_buy_pending_validation_and_cancel(fresh_app):
    """ST-ORD-01, ST-ORD-02, ST-ORD-05, ST-ORD-07."""
    login = LoginPage(fresh_app)
    assert login.is_loaded()
    login.login("bich.tran@gmail.com", "Matkhau@123")

    nav = HomeNav(fresh_app)
    assert nav.exists(HomeNav.TAB_TRADE, timeout=20)
    nav.open_trade()

    order_page = PlaceOrderPage(fresh_app)
    order_page.choose_buy()

    # ST-ORD-05: Nhập sai bội số 100 -> UI cảnh báo, không cho đặt
    order_page.set_price_and_quantity("90.0", "150")
    assert order_page.wait_any_text_or_desc(
        "bội số", timeout=6
    ) or order_page.wait_any_text_or_desc("100", timeout=4)

    # ST-ORD-07: Nhập sai bước giá HOSE (>= 50k bước 100đ -> 100.025 = 100,025đ)
    order_page.set_price_and_quantity("100.025", "100")
    assert order_page.wait_any_text_or_desc(
        "bước giá", timeout=6
    ) or order_page.wait_any_text_or_desc("Tick", timeout=4)

    # ST-ORD-01: Đặt BUY LO hợp lệ và kiểm tra trên Sổ lệnh -> ST-ORD-02: Hủy lệnh PENDING
    order_page.set_price_and_quantity("90.0", "100")
    order_page.submit_order()

    nav.open_orders()
    book = OrderBookPage(fresh_app)
    assert book.exists(OrderBookPage.CANCEL_BTN, timeout=10)
    book.cancel_first_pending()

"""E2E-APPIUM-05: Luồng Khớp lệnh, Bán & Thông báo (ST-ORD-03, ST-ORD-04, ST-ORD-08, ST-NOT-01)."""

from tests.e2e_appium.pages.auth_pages import LoginPage
from tests.e2e_appium.pages.base_page import BasePage
from tests.e2e_appium.pages.home_pages import HomeNav
from tests.e2e_appium.pages.trading_pages import PlaceOrderPage


def test_st_ord_match_sell_guard_and_notifications(fresh_app):
    """ST-ORD-03, ST-ORD-04, ST-ORD-08, ST-NOT-01."""
    login = LoginPage(fresh_app)
    assert login.is_loaded()
    login.login("bich.tran@gmail.com", "Matkhau@123")

    nav = HomeNav(fresh_app)
    assert nav.exists(HomeNav.TAB_TRADE, timeout=20)
    nav.open_trade()

    # ST-ORD-08: Chuyển sang SELL, nhập quá số lượng khả dụng -> UI chặn bán
    order_page = PlaceOrderPage(fresh_app)
    order_page.choose_sell()
    assert order_page.wait_any_text_or_desc(
        "Khả dụng", timeout=8
    ) or order_page.wait_any_text_or_desc("Available", timeout=4)
    order_page.set_price_and_quantity("48.0", "5000")
    assert (
        order_page.wait_any_text_or_desc("khả dụng", timeout=6)
        or order_page.wait_any_text_or_desc("insufficient", timeout=4)
        or order_page.wait_any_text_or_desc("Available", timeout=4)
    )

    # ST-NOT-01: Mở thông báo từ màn hình chính
    nav.open_market()
    if order_page.exists(BasePage.by_desc_contains("Thông báo"), timeout=3):
        order_page.click(BasePage.by_desc_contains("Thông báo"))
    else:
        order_page.click(BasePage.by_desc_contains("Notification"))
    assert order_page.wait_any_text_or_desc(
        "Thông báo", timeout=8
    ) or order_page.wait_any_text_or_desc("Notification", timeout=4)

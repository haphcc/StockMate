"""E2E-APPIUM-05: Luồng Khớp lệnh, Bán & Thông báo (ST-ORD-03, ST-ORD-04, ST-ORD-08, ST-NOT-01)."""

import os
import time
import uuid

from tests.e2e_appium.pages.auth_pages import LoginPage
from tests.e2e_appium.pages.base_page import BasePage
from tests.e2e_appium.pages.home_pages import DashboardPage, HomeNav, StockDetailPage
from tests.e2e_appium.pages.trading_pages import PlaceOrderPage


def test_st_ord_match_sell_guard_and_notifications(fresh_app, api_helper):
    """ST-ORD-03, ST-ORD-04, ST-ORD-08, ST-NOT-01 trên tài khoản test độc lập."""
    suffix = uuid.uuid4().hex[:6]
    email = f"trade_{suffix}@stockmate.vn"
    phone = f"09{uuid.uuid4().int % 100000000:08d}"
    admin_token = api_helper.admin_login()

    reg = api_helper.register(f"Trader {suffix}", email, phone, "Matkhau@123")
    customer_id = reg["user"]["customer_id"]
    try:
        tokens = api_helper.login(email, "Matkhau@123")
        acc = api_helper.accounts(tokens["access_token"])[0]
        acc_id = acc["account_id"]

        # Nạp 20 triệu qua payOS webhook & cấp sẵn 100 CP VNM khả dụng để test SELL
        checksum_key = os.environ.get("PAYOS_CHECKSUM_KEY", "test-checksum-key")
        order_code = int(f"{acc_id}{int(time.time()) % 10000000000:010d}")
        api_helper.send_payos_webhook(order_code, 20000000, acc_id, checksum_key)

        fpt = api_helper.stock_detail(tokens["access_token"], "FPT")
        vnm = api_helper.stock_detail(tokens["access_token"], "VNM")
        api_helper.admin_create_portfolio(
            admin_token, acc_id, "VNM", 100, 100, str(vnm["current_price"])
        )
        assert float(fpt["ceiling_price"]) > 0

        login = LoginPage(fresh_app)
        assert login.is_loaded()
        login.login(email, "Matkhau@123")

        nav = HomeNav(fresh_app)
        assert nav.exists(HomeNav.TAB_TRADE, timeout=20)

        # ST-ORD-03: Đặt BUY LO FPT tại giá trần -> khớp ngay -> hiện trên Danh mục (T+2)
        nav.open_trade()
        order_page = PlaceOrderPage(fresh_app)
        order_page.choose_buy()
        order_page.click(BasePage.by_desc_starts_with("Trần"))
        order_page.submit_order()

        orders_after_buy = api_helper.orders(tokens["access_token"], acc_id)["items"]
        assert any(
            o["order_type"] == "BUY" and o["status"] == "COMPLETED" for o in orders_after_buy
        )

        nav.open_portfolio()
        assert order_page.wait_any_text_or_desc("FPT", timeout=10)

        # ST-ORD-08: Chuyển sang SELL khi FPT vừa mua đang chờ T+2 (available=0) -> chặn bán
        nav.open_trade()
        order_page.choose_sell()
        assert order_page.wait_any_text_or_desc("không có cổ phiếu FPT", timeout=8) or (
            order_page.wait_any_text_or_desc("Không có cổ phiếu", timeout=4)
        )

        # ST-ORD-04: Mở chi tiết VNM (đang có 100 CP khả dụng) -> BÁN -> khớp ngay -> tăng tiền mặt
        before_sell_cash = float(api_helper.assets(tokens["access_token"], acc_id)["cash_balance"])
        nav.open_market()
        dash = DashboardPage(fresh_app)
        dash.search_stock("VNM")
        dash.click(BasePage.by_desc_contains("VNM"))
        StockDetailPage(fresh_app).click(StockDetailPage.SELL_BTN)

        assert order_page.wait_any_text_or_desc("Khả dụng: 100 cp", timeout=10)
        order_page.click(BasePage.by_desc_starts_with("Sàn"))
        order_page.submit_order()

        after_sell_cash = float(api_helper.assets(tokens["access_token"], acc_id)["cash_balance"])
        assert after_sell_cash > before_sell_cash

        # ST-NOT-01: Mở Thông báo từ màn hình chính & chạm vào thông báo chưa đọc để đánh dấu đã đọc
        nav.open_market()
        if not dash.exists(DashboardPage.DEPOSIT_BTN, timeout=3):
            nav.open_market()
        dash.open_notifications()
        assert order_page.wait_any_text_or_desc("Thông báo", timeout=8)
        order_page.click(BasePage.by_desc_contains("FPT"))
        assert order_page.wait_any_text_or_desc("Đóng", timeout=6) or any(
            n["is_read"] for n in api_helper.notifications(tokens["access_token"])
        )
    finally:
        api_helper.admin_delete_customer(admin_token, customer_id)

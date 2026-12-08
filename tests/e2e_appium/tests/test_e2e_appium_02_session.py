"""E2E-APPIUM-02: Luồng Phiên & Đổi tài khoản (ST-AUTH-05, ST-AUTH-07, ST-AUTH-08, SEC-SES-03)."""

import uuid

from tests.e2e_appium.pages.auth_pages import LoginPage
from tests.e2e_appium.pages.home_pages import DashboardPage, HomeNav


def test_st_auth_07_and_05_session_restore_and_clean_logout(fresh_app):
    """ST-AUTH-07, ST-AUTH-05, SEC-SES-03: Khôi phục phiên khi mở lại app & đăng xuất sạch."""
    login = LoginPage(fresh_app)
    assert login.is_loaded()
    login.login("bich.tran@gmail.com", "Matkhau@123")

    nav = HomeNav(fresh_app)
    assert nav.exists(HomeNav.TAB_MARKET, timeout=20)

    # ST-AUTH-07: Đóng và mở lại app phải khôi phục phiên trực tiếp vào màn hình chính
    fresh_app.terminate_app("vn.stockmate.stockmate")
    fresh_app.activate_app("vn.stockmate.stockmate")
    assert nav.exists(HomeNav.TAB_MARKET, timeout=25)

    # ST-AUTH-05 & SEC-SES-03: Đăng xuất -> nhấn Back / mở lại app không khôi phục phiên cũ
    DashboardPage(fresh_app).open_profile_menu_and_logout()
    assert login.is_loaded()
    fresh_app.back()
    fresh_app.terminate_app("vn.stockmate.stockmate")
    fresh_app.activate_app("vn.stockmate.stockmate")
    assert login.is_loaded()


def test_st_auth_08_switch_between_two_cash_accounts(fresh_app, api_helper):
    """ST-AUTH-08: Chuyển đổi qua lại giữa 2 tài khoản CASH của cùng một khách hàng."""
    suffix = uuid.uuid4().hex[:6]
    email = f"multi_{suffix}@stockmate.vn"
    phone = f"09{uuid.uuid4().int % 100000000:08d}"
    admin_token = api_helper.admin_login()

    reg = api_helper.register(f"Multi Acc {suffix}", email, phone, "Matkhau@123")
    customer_id = reg["user"]["customer_id"]
    try:
        tokens = api_helper.login(email, "Matkhau@123")
        acc1 = api_helper.accounts(tokens["access_token"])[0]
        acc2 = api_helper.admin_create_account(admin_token, customer_id, "5000000.00")

        login = LoginPage(fresh_app)
        assert login.is_loaded()
        login.login(email, "Matkhau@123")

        nav = HomeNav(fresh_app)
        assert nav.exists(HomeNav.TAB_MARKET, timeout=20)

        dash = DashboardPage(fresh_app)
        assert dash.wait_any_text_or_desc(acc1["account_number"], timeout=10)
        assert dash.wait_any_text_or_desc("100.000", timeout=8)

        dash.switch_to_account(acc2["account_number"], acc1["account_number"])
        assert dash.wait_any_text_or_desc(acc2["account_number"], timeout=10)
        assert dash.wait_any_text_or_desc("5.000.000", timeout=10)

        dash.switch_to_account(acc1["account_number"], acc2["account_number"])
        assert dash.wait_any_text_or_desc(acc1["account_number"], timeout=10)
    finally:
        api_helper.admin_delete_customer(admin_token, customer_id)

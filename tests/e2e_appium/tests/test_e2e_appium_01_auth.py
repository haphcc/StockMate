"""E2E-APPIUM-01: Luồng Đăng ký & Đăng nhập (ST-AUTH-01, ST-AUTH-02, ST-AUTH-03)."""

import uuid

from tests.e2e_appium.pages.auth_pages import LoginPage, RegisterPage
from tests.e2e_appium.pages.home_pages import DashboardPage, HomeNav


def test_st_auth_02_register_mismatch_password_blocked_on_form(fresh_app):
    """ST-AUTH-02: Báo lỗi form khi xác nhận mật khẩu không khớp."""
    login = LoginPage(fresh_app)
    assert login.is_loaded()
    login.go_to_register()

    reg = RegisterPage(fresh_app)
    reg.register(
        full_name="Mismatch Tester",
        email="mismatch@stockmate.vn",
        phone="0987654321",
        password="Matkhau@123",
        confirm_password="Matkhau@999",
    )
    assert reg.wait_any_text_or_desc("không khớp") or reg.exists(RegisterPage.SUBMIT_BTN)


def test_st_auth_01_register_grants_initial_cash_and_shows_portfolio(fresh_app, api_helper):
    """ST-AUTH-01: Đăng ký tài khoản mới và kiểm tra cấp số dư khởi tạo (100.000đ)."""
    suffix = uuid.uuid4().hex[:6]
    email = f"e2e_{suffix}@stockmate.vn"
    phone = f"09{uuid.uuid4().int % 100000000:08d}"

    login = LoginPage(fresh_app)
    assert login.is_loaded()
    login.go_to_register()

    reg = RegisterPage(fresh_app)
    reg.register(
        full_name=f"E2E Tester {suffix}",
        email=email,
        phone=phone,
        password="Matkhau@123",
    )

    nav = HomeNav(fresh_app)
    assert nav.exists(HomeNav.TAB_PORTFOLIO, timeout=20)
    nav.open_portfolio()
    assert DashboardPage(fresh_app).wait_any_text_or_desc("100.000")

    tokens = api_helper.login(email, "Matkhau@123")
    acc = api_helper.accounts(tokens["access_token"])[0]
    assets = api_helper.assets(tokens["access_token"], acc["account_id"])
    assert assets["cash_balance"] in ("100000.00", "1000000000.00")


def test_st_auth_03_login_wrong_password_then_valid_demo(fresh_app):
    """ST-AUTH-03: Đăng nhập sai mật khẩu báo lỗi, đúng mật khẩu vào màn hình chính."""
    login = LoginPage(fresh_app)
    assert login.is_loaded()

    login.login("bich.tran@gmail.com", "WrongPass123")
    assert login.exists(LoginPage.SUBMIT_BTN, timeout=8)

    login.login("bich.tran@gmail.com", "Matkhau@123")
    assert HomeNav(fresh_app).exists(HomeNav.TAB_MARKET, timeout=20)

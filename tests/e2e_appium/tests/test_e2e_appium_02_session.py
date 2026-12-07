"""E2E-APPIUM-02: Luồng Phiên & Đổi tài khoản (ST-AUTH-05, ST-AUTH-07, ST-AUTH-08, SEC-SES-03)."""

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
    assert nav.exists(HomeNav.TAB_MARKET, timeout=20)

    # ST-AUTH-05 & SEC-SES-03: Đăng xuất -> nhấn Back / mở lại app không khôi phục phiên cũ
    DashboardPage(fresh_app).open_profile_menu_and_logout()
    assert login.is_loaded()
    fresh_app.back()
    fresh_app.terminate_app("vn.stockmate.stockmate")
    fresh_app.activate_app("vn.stockmate.stockmate")
    assert login.is_loaded()

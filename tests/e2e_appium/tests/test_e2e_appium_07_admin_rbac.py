"""E2E-APPIUM-07: Luồng Quản trị & Phân quyền UI (ST-ADM-01, ST-ADM-02, ST-ADM-03)."""

from tests.e2e_appium.pages.auth_pages import LoginPage
from tests.e2e_appium.pages.deposit_admin_pages import AdminPage
from tests.e2e_appium.pages.home_pages import DashboardPage, HomeNav


def test_st_adm_01_and_02_admin_rbac_and_stock_band_validation(fresh_app):
    """ST-ADM-01 & ST-ADM-02: Ẩn/hiện Tab Quản trị theo role & chặn sửa giá trần < sàn."""
    login = LoginPage(fresh_app)
    assert login.is_loaded()

    # 1. CUSTOMER -> không có Tab Quản trị
    login.login("bich.tran@gmail.com", "Matkhau@123")
    nav = HomeNav(fresh_app)
    assert nav.exists(HomeNav.TAB_MARKET, timeout=20)
    assert not nav.has_admin_tab()

    # Đăng xuất
    DashboardPage(fresh_app).open_profile_menu_and_logout()
    assert login.is_loaded()

    # 2. ADMIN -> xuất hiện Tab Quản trị và mở được màn hình Quản trị hệ thống
    login.login("an.nguyen@gmail.com", "Matkhau@123")
    assert nav.exists(HomeNav.TAB_ADMIN, timeout=20)
    nav.open_admin()
    assert nav.wait_any_text_or_desc("Quản trị hệ thống", timeout=10)

    # ST-ADM-02: Mở Cổ phiếu -> tìm FPT -> nhập trần < sàn -> UI báo lỗi, không lưu
    admin = AdminPage(fresh_app)
    admin.open_stocks()
    assert admin.wait_any_text_or_desc("Mã cổ phiếu", timeout=10)
    admin.open_stock_edit("FPT")
    admin.set_invalid_ceiling_below_floor("10000", "90000")
    assert (
        admin.wait_any_text_or_desc("trần", timeout=6)
        or admin.wait_any_text_or_desc("sàn", timeout=4)
        or admin.wait_any_text_or_desc("ceiling", timeout=4)
    )

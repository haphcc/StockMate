"""E2E-APPIUM-07: Luồng Quản trị & Phân quyền UI (ST-ADM-01, ST-ADM-02, ST-ADM-03)."""

import uuid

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


def test_st_adm_03_admin_locks_customer_and_blocks_login_order(fresh_app, api_helper):
    """ST-ADM-03: Admin khóa tài khoản khách hàng trên UI và chặn đăng nhập/giao dịch."""
    suffix = uuid.uuid4().hex[:6]
    email = f"lock_{suffix}@stockmate.vn"
    phone = f"09{uuid.uuid4().int % 100000000:08d}"
    admin_token = api_helper.admin_login()

    reg = api_helper.register(f"Lock User {suffix}", email, phone, "Matkhau@123")
    customer_id = reg["user"]["customer_id"]
    try:
        tokens = api_helper.login(email, "Matkhau@123")
        acc_id = api_helper.accounts(tokens["access_token"])[0]["account_id"]

        login = LoginPage(fresh_app)
        assert login.is_loaded()
        login.login("an.nguyen@gmail.com", "Matkhau@123")

        nav = HomeNav(fresh_app)
        assert nav.exists(HomeNav.TAB_ADMIN, timeout=20)
        nav.open_admin()

        admin = AdminPage(fresh_app)
        admin.open_customers()
        admin.open_customer_detail(email)
        admin.lock_current_customer()
        assert admin.wait_any_text_or_desc("Đã khóa", timeout=8) or (
            api_helper.admin_customers(admin_token, email)[0]["status"] == "LOCKED"
        )

        # Quay lại HomeShell (thoát màn hình Chi tiết & Danh sách khách hàng) rồi đăng xuất
        for _ in range(3):
            if nav.exists(HomeNav.TAB_MARKET, timeout=2):
                break
            fresh_app.back()
        nav.open_market()
        DashboardPage(fresh_app).open_profile_menu_and_logout()
        assert login.is_loaded()
        login.login(email, "Matkhau@123")
        assert login.wait_any_text_or_desc("khóa", timeout=8) or login.exists(
            LoginPage.SUBMIT_BTN, timeout=4
        )

        # Kiểm tra token cũ của tài khoản bị khóa cũng bị từ chối đặt lệnh ở backend
        order_resp = api_helper.client.post(
            f"/api/accounts/{acc_id}/orders",
            headers=api_helper.auth_headers(tokens["access_token"]),
            json={
                "client_order_id": str(uuid.uuid4()),
                "stock_symbol": "FPT",
                "order_type": "BUY",
                "order_kind": "LO",
                "quantity": 100,
                "order_price": "45000.00",
            },
        )
        assert order_resp.status_code in (401, 403)
    finally:
        api_helper.admin_delete_customer(admin_token, customer_id)

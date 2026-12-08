"""E2E-APPIUM-06: Luồng Nạp tiền & Đa ngôn ngữ (ST-PAY-01, ST-LOC-01)."""

import os
import time

from tests.e2e_appium.pages.auth_pages import LoginPage
from tests.e2e_appium.pages.deposit_admin_pages import DepositPage
from tests.e2e_appium.pages.home_pages import DashboardPage, HomeNav


def test_st_loc_01_language_switch_and_st_pay_01_hybrid_deposit(fresh_app, api_helper):
    """ST-LOC-01: Chuyển VI <-> EN; ST-PAY-01: Tạo QR nạp tiền + gửi webhook payOS giả lập."""
    login = LoginPage(fresh_app)
    assert login.is_loaded()

    # ST-LOC-01
    login.switch_to_en()
    assert login.wait_any_text_or_desc("Sign In", timeout=6)
    login.switch_to_vi()
    assert login.wait_any_text_or_desc("Đăng nhập", timeout=6)

    login.login("bich.tran@gmail.com", "Matkhau@123")
    nav = HomeNav(fresh_app)
    assert nav.exists(HomeNav.TAB_MARKET, timeout=20)

    # ST-PAY-01 (Hybrid: UI tạo QR + Test runner gửi webhook payOS giả lập)
    tokens = api_helper.login("bich.tran@gmail.com", "Matkhau@123")
    acc = api_helper.accounts(tokens["access_token"])[0]
    before_cash = float(
        api_helper.assets(tokens["access_token"], acc["account_id"])["cash_balance"]
    )

    dash = DashboardPage(fresh_app)
    dash.open_deposit()

    deposit = DepositPage(fresh_app)
    deposit.create_qr("5000000")

    checksum_key = os.environ.get("PAYOS_CHECKSUM_KEY", "test-checksum-key")
    order_code = int(f"{acc['account_id']}{int(time.time()) % 10000000000:010d}")
    api_helper.send_payos_webhook(order_code, 5000000, acc["account_id"], checksum_key)

    after_cash = float(api_helper.assets(tokens["access_token"], acc["account_id"])["cash_balance"])
    assert after_cash == before_cash + 5000000.0

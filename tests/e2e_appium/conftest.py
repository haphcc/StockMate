"""Shared Appium UiAutomator2 & API cross-verification fixtures for System E2E tests."""

import hashlib
import hmac
import os
import subprocess
from pathlib import Path

import httpx
import pytest
from appium import webdriver
from appium.options.android import UiAutomator2Options
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / "backend" / ".env")
DEFAULT_APK = ROOT_DIR / "mobile" / "build" / "app" / "outputs" / "flutter-apk" / "app-debug.apk"
REPORTS_DIR = ROOT_DIR / "reports" / "e2e_appium"


class ApiHelper:
    """REST client for setting up state and cross-verifying UI against PostgreSQL/FastAPI."""

    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.client = httpx.Client(base_url=self.base_url, timeout=15.0)

    def login(self, email: str, password: str) -> dict:
        resp = self.client.post("/api/auth/login", json={"email": email, "password": password})
        resp.raise_for_status()
        return resp.json()

    def auth_headers(self, token: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    def accounts(self, token: str) -> list[dict]:
        resp = self.client.get("/api/accounts", headers=self.auth_headers(token))
        resp.raise_for_status()
        return resp.json()

    def assets(self, token: str, account_id: int) -> dict:
        resp = self.client.get(
            f"/api/accounts/{account_id}/assets", headers=self.auth_headers(token)
        )
        resp.raise_for_status()
        return resp.json()

    def orders(self, token: str, account_id: int) -> dict:
        resp = self.client.get(
            f"/api/accounts/{account_id}/orders", headers=self.auth_headers(token)
        )
        resp.raise_for_status()
        return resp.json()

    def remove_watchlist(self, token: str, symbol: str) -> None:
        self.client.delete(f"/api/watchlist/{symbol}", headers=self.auth_headers(token))

    def register(self, full_name: str, email: str, phone_number: str, password: str) -> dict:
        resp = self.client.post(
            "/api/auth/register",
            json={
                "full_name": full_name,
                "email": email,
                "phone_number": phone_number,
                "password": password,
            },
        )
        resp.raise_for_status()
        return resp.json()

    def portfolios(self, token: str, account_id: int) -> list[dict]:
        resp = self.client.get(
            f"/api/accounts/{account_id}/portfolio", headers=self.auth_headers(token)
        )
        resp.raise_for_status()
        return resp.json()

    def notifications(self, token: str) -> list[dict]:
        resp = self.client.get("/api/notifications", headers=self.auth_headers(token))
        resp.raise_for_status()
        return resp.json()

    def stock_detail(self, token: str, symbol: str) -> dict:
        resp = self.client.get(f"/api/stocks/{symbol}", headers=self.auth_headers(token))
        resp.raise_for_status()
        return resp.json()

    def admin_login(self) -> str:
        return self.login("an.nguyen@gmail.com", "Matkhau@123")["access_token"]

    def admin_create_account(self, admin_token: str, customer_id: int, cash_balance: str) -> dict:
        resp = self.client.post(
            "/api/admin/accounts",
            headers=self.auth_headers(admin_token),
            json={
                "customer_id": customer_id,
                "account_type": "CASH",
                "cash_balance": cash_balance,
                "status": "ACTIVE",
            },
        )
        resp.raise_for_status()
        return resp.json()

    def admin_create_portfolio(
        self,
        admin_token: str,
        account_id: int,
        stock_symbol: str,
        quantity: int,
        available_quantity: int,
        average_price: str,
    ) -> dict:
        resp = self.client.post(
            "/api/admin/portfolios",
            headers=self.auth_headers(admin_token),
            json={
                "account_id": account_id,
                "stock_symbol": stock_symbol,
                "quantity": quantity,
                "available_quantity": available_quantity,
                "blocked_quantity": 0,
                "average_price": average_price,
            },
        )
        resp.raise_for_status()
        return resp.json()

    def admin_customers(self, admin_token: str, q: str) -> list[dict]:
        resp = self.client.get(
            "/api/admin/customers",
            headers=self.auth_headers(admin_token),
            params={"q": q},
        )
        resp.raise_for_status()
        return resp.json()["items"]

    def admin_delete_customer(self, admin_token: str, customer_id: int) -> None:
        self.client.delete(
            f"/api/admin/customers/{customer_id}",
            headers=self.auth_headers(admin_token),
        )

    def send_payos_webhook(self, order_code: int, amount: int, account_id: int, checksum_key: str):
        data = {
            "orderCode": order_code,
            "amount": amount,
            "description": f"NAP {account_id}",
        }
        sorted_parts = [f"{k}={data[k]}" for k in sorted(data.keys())]
        signature = hmac.new(
            checksum_key.encode("utf-8"),
            "&".join(sorted_parts).encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        payload = {"code": "00", "desc": "success", "data": data, "signature": signature}
        resp = self.client.post("/api/payments/payos/webhook", json=payload)
        resp.raise_for_status()
        return resp.json()

    def close(self) -> None:
        self.client.close()


@pytest.fixture(scope="session")
def api_helper() -> ApiHelper:
    base_url = os.environ.get("E2E_API_BASE_URL", "http://127.0.0.1:8000")
    helper = ApiHelper(base_url)
    yield helper
    helper.close()


@pytest.fixture(scope="session")
def appium_driver():
    appium_url = os.environ.get("APPIUM_SERVER_URL", "http://127.0.0.1:4723")
    apk_path = Path(os.environ.get("STOCKMATE_APK_PATH", str(DEFAULT_APK)))
    if not apk_path.exists():
        pytest.fail(f"APK not found at {apk_path}. Run `flutter build apk --debug` first.")

    options = UiAutomator2Options()
    options.platform_name = "Android"
    options.automation_name = "UiAutomator2"
    options.device_name = os.environ.get("ANDROID_DEVICE_NAME", "Android Emulator")
    options.app = str(apk_path)
    options.app_package = "vn.stockmate.stockmate"
    options.app_activity = ".MainActivity"
    options.auto_grant_permissions = True
    options.new_command_timeout = 180
    options.no_reset = False

    driver = webdriver.Remote(appium_url, options=options)
    driver.implicitly_wait(3)
    yield driver
    driver.quit()


@pytest.fixture()
def fresh_app(appium_driver):
    """Ensure clean app launch (cleared storage/session) for each test case."""
    pkg = "vn.stockmate.stockmate"
    appium_driver.terminate_app(pkg)
    subprocess.run(["adb", "shell", "pm", "clear", pkg], capture_output=True, check=False)
    subprocess.run(
        ["adb", "shell", "pm", "grant", pkg, "android.permission.POST_NOTIFICATIONS"],
        capture_output=True,
        check=False,
    )
    appium_driver.activate_app(pkg)
    yield appium_driver


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    if rep.when == "call" and rep.failed:
        driver = item.funcargs.get("appium_driver") or item.funcargs.get("fresh_app")
        if driver is not None:
            REPORTS_DIR.mkdir(parents=True, exist_ok=True)
            safe_name = item.name.replace("/", "_").replace(":", "_")
            try:
                driver.save_screenshot(str(REPORTS_DIR / f"{safe_name}.png"))
            except Exception:
                pass
            try:
                (REPORTS_DIR / f"{safe_name}.xml").write_text(driver.page_source, encoding="utf-8")
            except Exception:
                pass
            try:
                logcat = subprocess.run(
                    ["adb", "logcat", "-d", "-t", "200"],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                )
                (REPORTS_DIR / f"{safe_name}_logcat.txt").write_text(
                    logcat.stdout, encoding="utf-8"
                )
            except Exception:
                pass

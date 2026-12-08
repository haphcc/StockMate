"""Page Objects for Deposit and Admin screens."""

from appium.webdriver.common.appiumby import AppiumBy

from .base_page import BasePage


class DepositPage(BasePage):
    AMOUNT_INPUT = BasePage.by_res_id("deposit_amount_input")
    GENERATE_QR_BTN = BasePage.by_res_id("deposit_generate_qr_btn")

    def create_qr(self, amount: str) -> None:
        self.type_text(self.AMOUNT_INPUT, amount)
        self.hide_keyboard_safe()
        self.click(self.GENERATE_QR_BTN)


class AdminPage(BasePage):
    STOCK_CEIL_INPUT = BasePage.by_res_id("admin_stock_ceiling_input")
    STOCK_FLOOR_INPUT = BasePage.by_res_id("admin_stock_floor_input")
    STOCK_SAVE_BTN = BasePage.by_res_id("admin_stock_save_btn")

    def open_stocks(self) -> None:
        if self.exists(BasePage.by_desc_contains("giá trần/sàn"), timeout=4):
            self.click(BasePage.by_desc_contains("giá trần/sàn"))
        elif self.exists(BasePage.by_desc_contains("ceil/floor"), timeout=3):
            self.click(BasePage.by_desc_contains("ceil/floor"))
        else:
            self.click(BasePage.by_desc_contains("giá trần/sàn"))

    def open_customers(self) -> None:
        if self.exists(BasePage.by_desc_contains("thêm, sửa, khóa, xóa"), timeout=4):
            self.click(BasePage.by_desc_contains("thêm, sửa, khóa, xóa"))
        else:
            self.click(BasePage.by_desc_contains("list, add, edit, lock"))

    def open_customer_detail(self, keyword: str) -> None:
        if not self.exists(BasePage.by_desc_contains(keyword), timeout=4):
            search = self.find((AppiumBy.CLASS_NAME, "android.widget.EditText"), timeout=8)
            search.click()
            search.send_keys(keyword)
            self.hide_keyboard_safe()
        self.click(BasePage.by_desc_contains(keyword))

    def lock_current_customer(self) -> None:
        if self.exists(BasePage.by_desc_contains("Khóa tài khoản"), timeout=6):
            self.click(BasePage.by_desc_contains("Khóa tài khoản"))
        else:
            self.click(BasePage.by_desc_contains("Lock Account"))
        if self.exists(BasePage.by_acc_id("Khóa"), timeout=4):
            self.click(BasePage.by_acc_id("Khóa"))
        else:
            self.click(BasePage.by_acc_id("Lock"))

    def open_stock_edit(self, symbol: str) -> None:
        if not self.exists(BasePage.by_desc_contains(symbol), timeout=4):
            search = self.find((AppiumBy.CLASS_NAME, "android.widget.EditText"), timeout=8)
            search.click()
            search.send_keys(symbol)
            self.hide_keyboard_safe()
        self.click(BasePage.by_desc_contains(symbol))

    def set_invalid_ceiling_below_floor(self, ceiling: str, floor: str) -> None:
        self.type_text(self.STOCK_CEIL_INPUT, ceiling)
        self.type_text(self.STOCK_FLOOR_INPUT, floor)
        self.hide_keyboard_safe()
        self.click(self.STOCK_SAVE_BTN)

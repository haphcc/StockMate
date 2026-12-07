"""Page Objects for Deposit and Admin screens."""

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
        if self.exists(BasePage.by_desc_contains("Mã cổ phiếu"), timeout=4):
            self.click(BasePage.by_desc_contains("Mã cổ phiếu"))
        else:
            self.click(BasePage.by_desc_contains("Stock Symbols"))

    def open_stock_edit(self, symbol: str) -> None:
        self.click(BasePage.by_desc_contains(symbol))

    def set_invalid_ceiling_below_floor(self, ceiling: str, floor: str) -> None:
        self.type_text(self.STOCK_CEIL_INPUT, ceiling)
        self.type_text(self.STOCK_FLOOR_INPUT, floor)
        self.hide_keyboard_safe()
        self.click(self.STOCK_SAVE_BTN)

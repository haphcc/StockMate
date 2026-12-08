"""Page Objects for Trading, OrderBook, Portfolio, and Notifications."""

from .base_page import BasePage


class PlaceOrderPage(BasePage):
    SIDE_BUY = BasePage.by_res_id("order_side_buy")
    SIDE_SELL = BasePage.by_res_id("order_side_sell")
    PRICE_INPUT = BasePage.by_res_id("order_price_input")
    QTY_INPUT = BasePage.by_res_id("order_quantity_input")
    REVIEW_BTN = BasePage.by_res_id("order_review_btn")
    CONFIRM_BTN = BasePage.by_res_id("order_confirm_btn")

    def choose_buy(self) -> None:
        self.find(self.SIDE_BUY, timeout=15)
        self.click(self.SIDE_BUY)

    def choose_sell(self) -> None:
        self.find(self.SIDE_SELL, timeout=15)
        self.click(self.SIDE_SELL)

    def set_price_and_quantity(self, price_k: str, quantity: str) -> None:
        self.type_text(self.PRICE_INPUT, price_k)
        self.type_text(self.QTY_INPUT, quantity)
        self.hide_keyboard_safe()

    def submit_order(self) -> None:
        self.click(self.REVIEW_BTN)
        self.click(self.CONFIRM_BTN)
        self.hide_keyboard_safe()
        try:
            sb = self.find(BasePage.by_desc_contains("Đã gửi lệnh"), timeout=6)
            r = sb.rect
            cx = r["x"] + r["width"] // 2
            cy = r["y"] + r["height"] // 2
            self.driver.swipe(cx, cy, cx, cy + 250, 200)
            self.wait.until(lambda d: "Xem sổ lệnh" not in d.page_source)
        except Exception:
            pass


class OrderBookPage(BasePage):
    CANCEL_BTN = BasePage.by_res_id("order_cancel_btn")

    def cancel_first_pending(self) -> None:
        self.click(self.CANCEL_BTN)

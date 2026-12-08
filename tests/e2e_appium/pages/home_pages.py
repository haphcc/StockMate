"""Page Objects for HomeShell navigation, Dashboard, StockDetail, and Watchlist."""

from appium.webdriver.common.appiumby import AppiumBy

from .base_page import BasePage


class HomeNav(BasePage):
    TAB_MARKET = BasePage.by_res_id("nav_tab_0")
    TAB_WATCHLIST = BasePage.by_res_id("nav_tab_1")
    TAB_TRADE = BasePage.by_res_id("nav_tab_2")
    TAB_ORDERS = BasePage.by_res_id("nav_tab_3")
    TAB_PORTFOLIO = BasePage.by_res_id("nav_tab_4")
    TAB_ADMIN = BasePage.by_res_id("nav_tab_5")

    def open_market(self) -> None:
        self.click(self.TAB_MARKET)

    def open_watchlist(self) -> None:
        self.click(self.TAB_WATCHLIST)

    def open_trade(self) -> None:
        self.click(self.TAB_TRADE)

    def open_orders(self) -> None:
        self.click(self.TAB_ORDERS)

    def open_portfolio(self) -> None:
        self.click(self.TAB_PORTFOLIO)

    def open_admin(self) -> None:
        self.click(self.TAB_ADMIN)

    def has_admin_tab(self) -> bool:
        return self.exists(self.TAB_ADMIN, timeout=4)


class DashboardPage(BasePage):
    DEPOSIT_BTN = BasePage.by_res_id("deposit_btn")
    CASH_BALANCE = BasePage.by_res_id("dashboard_cash_balance")
    SEARCH_INPUT = BasePage.by_res_id("stock_search_input")

    def open_search(self) -> None:
        # IconButton tooltip sets content-desc ("Tìm kiếm cổ phiếu" / "Search stocks")
        if self.exists(BasePage.by_desc_contains("Tìm kiếm"), timeout=3):
            self.click(BasePage.by_desc_contains("Tìm kiếm"))
        else:
            self.click(BasePage.by_desc_contains("Search"))

    def search_stock(self, keyword: str) -> None:
        self.open_search()
        self.type_text(self.SEARCH_INPUT, keyword)

    def open_deposit(self) -> None:
        self.click(self.DEPOSIT_BTN)

    def filter_exchange(self, exchange: str) -> None:
        self.click((AppiumBy.XPATH, f'//*[starts-with(@content-desc, "{exchange}\n")]'))

    def switch_to_account(
        self, account_number: str, current_account_number: str | None = None
    ) -> None:
        if self.exists(BasePage.by_desc_contains("Chọn tài khoản"), timeout=3):
            self.click(BasePage.by_desc_contains("Chọn tài khoản"))
        elif self.exists(BasePage.by_desc_contains("Select Account"), timeout=2):
            self.click(BasePage.by_desc_contains("Select Account"))
        elif current_account_number:
            self.click(BasePage.by_desc_contains(current_account_number))
        else:
            self.click(BasePage.by_desc_starts_with("Tài khoản 0"))
        self.click(BasePage.by_desc_contains(account_number))

    def open_notifications(self) -> None:
        if self.exists(BasePage.by_acc_id("Thông báo"), timeout=4):
            self.click(BasePage.by_acc_id("Thông báo"))
        else:
            self.click(BasePage.by_desc_contains("Notification"))

    def open_profile_menu_and_logout(self) -> None:
        if self.exists(BasePage.by_desc_contains("Tài khoản"), timeout=4):
            self.click(BasePage.by_desc_contains("Tài khoản"))
        else:
            self.click(BasePage.by_desc_contains("Account"))
        if self.exists(BasePage.by_desc_contains("Đăng xuất"), timeout=4):
            self.click(BasePage.by_desc_contains("Đăng xuất"))
        else:
            self.click(BasePage.by_desc_contains("Log Out"))
        if self.exists(BasePage.by_acc_id("Xác nhận"), timeout=4):
            self.click(BasePage.by_acc_id("Xác nhận"))
        else:
            self.click(BasePage.by_acc_id("Confirm"))


class StockDetailPage(BasePage):
    WATCHLIST_BTN = BasePage.by_res_id("stock_detail_watchlist_btn")
    BUY_BTN = BasePage.by_res_id("stock_detail_buy_btn")
    SELL_BTN = BasePage.by_res_id("stock_detail_sell_btn")

    def select_chart_range(self, range_name: str) -> None:
        res_loc = BasePage.by_res_id(f"chart_range_{range_name}")
        acc_loc = BasePage.by_acc_id(range_name)
        if self.exists(res_loc, timeout=2):
            self.click(res_loc)
        elif self.exists(acc_loc, timeout=2):
            self.click(acc_loc)
        else:
            self.click(acc_loc)

    def toggle_watchlist(self) -> None:
        if self.exists(self.WATCHLIST_BTN, timeout=2):
            self.click(self.WATCHLIST_BTN)
        else:
            self.click(BasePage.by_acc_id("Watchlist"))

"""E2E-APPIUM-03: Luồng Thị trường & Watchlist (ST-MKT-01, ST-MKT-03, ST-MKT-04, ST-MKT-06)."""

from tests.e2e_appium.pages.auth_pages import LoginPage
from tests.e2e_appium.pages.base_page import BasePage
from tests.e2e_appium.pages.home_pages import DashboardPage, HomeNav, StockDetailPage


def test_st_mkt_market_chart_watchlist_and_empty_search(fresh_app, api_helper):
    """ST-MKT-01, ST-MKT-03, ST-MKT-04, ST-MKT-06."""
    tokens = api_helper.login("bich.tran@gmail.com", "Matkhau@123")
    api_helper.remove_watchlist(tokens["access_token"], "FPT")

    login = LoginPage(fresh_app)
    assert login.is_loaded()
    login.login("bich.tran@gmail.com", "Matkhau@123")

    nav = HomeNav(fresh_app)
    assert nav.exists(HomeNav.TAB_MARKET, timeout=20)

    dash = DashboardPage(fresh_app)
    # ST-MKT-06: Tìm kiếm từ khóa không tồn tại -> Empty state
    dash.search_stock("ZZZZZZ")
    assert dash.wait_any_text_or_desc("Không tìm thấy", timeout=8) or dash.wait_any_text_or_desc(
        "No ", timeout=4
    )

    # ST-MKT-01: Tìm kiếm mã FPT và mở chi tiết
    dash.type_text(DashboardPage.SEARCH_INPUT, "FPT")
    dash.click(BasePage.by_desc_contains("FPT"))

    detail = StockDetailPage(fresh_app)
    # ST-MKT-03: Xem biểu đồ 1M / 3M / 6M
    for r in ("1M", "3M", "6M"):
        detail.select_chart_range(r)
        assert detail.wait_any_text_or_desc("FPT")

    # ST-MKT-04: Thêm vào Watchlist, kiểm tra xuất hiện và xóa khỏi Watchlist trên UI
    detail.toggle_watchlist()
    fresh_app.back()
    nav.open_watchlist()
    assert dash.wait_any_text_or_desc("FPT", timeout=10)

    dash.click(BasePage.by_desc_contains("FPT"))
    detail.toggle_watchlist()
    detail.wait_any_text_or_desc("FPT", timeout=4)
    fresh_app.back()
    assert dash.wait_any_text_or_desc("VNM", timeout=8)
    detail.wait.until(lambda d: "FPT" not in d.page_source)

    # ST-MKT-01 (phần lọc sàn): Quay lại Thị trường chọn bộ lọc HOSE / HNX / Tất cả
    nav.open_market()
    dash.filter_exchange("HOSE")
    assert dash.wait_any_text_or_desc("FPT", timeout=8)
    dash.filter_exchange("HNX")
    assert dash.wait_any_text_or_desc("SHS", timeout=8) or dash.wait_any_text_or_desc(
        "HNX", timeout=6
    )
    dash.filter_exchange("Tất cả")

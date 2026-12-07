"""Base Page Object helpers for Flutter Android UiAutomator2."""

from appium.webdriver.common.appiumby import AppiumBy
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


class BasePage:
    def __init__(self, driver, timeout: int = 15) -> None:
        self.driver = driver
        self.wait = WebDriverWait(driver, timeout)

    @staticmethod
    def by_res_id(res_id: str) -> tuple[str, str]:
        return (
            AppiumBy.ANDROID_UIAUTOMATOR,
            f'new UiSelector().resourceId("{res_id}")',
        )

    @staticmethod
    def by_acc_id(acc_id: str) -> tuple[str, str]:
        return (AppiumBy.ACCESSIBILITY_ID, acc_id)

    @staticmethod
    def by_desc_contains(text: str) -> tuple[str, str]:
        return (
            AppiumBy.ANDROID_UIAUTOMATOR,
            f'new UiSelector().descriptionContains("{text}")',
        )

    @staticmethod
    def by_text_contains(text: str) -> tuple[str, str]:
        return (
            AppiumBy.ANDROID_UIAUTOMATOR,
            f'new UiSelector().textContains("{text}")',
        )

    def find(self, locator: tuple[str, str], timeout: int | None = None):
        wait = self.wait if timeout is None else WebDriverWait(self.driver, timeout)
        return wait.until(EC.presence_of_element_located(locator))

    def click(self, locator: tuple[str, str], timeout: int | None = None) -> None:
        wait = self.wait if timeout is None else WebDriverWait(self.driver, timeout)
        el = wait.until(EC.element_to_be_clickable(locator))
        el.click()

    def type_text(self, container_locator: tuple[str, str], text: str) -> None:
        el = self.find(container_locator)
        el.click()
        # Flutter TextField inside Semantics container may put EditText as child
        try:
            edit = el.find_element(AppiumBy.CLASS_NAME, "android.widget.EditText")
        except Exception:
            edit = el
        edit.clear()
        edit.send_keys(text)

    def exists(self, locator: tuple[str, str], timeout: int = 4) -> bool:
        try:
            self.find(locator, timeout=timeout)
            return True
        except TimeoutException:
            return False

    def wait_any_text_or_desc(self, snippet: str, timeout: int = 12) -> bool:
        try:
            WebDriverWait(self.driver, timeout).until(lambda d: snippet in d.page_source)
            return True
        except TimeoutException:
            return False

    def hide_keyboard_safe(self) -> None:
        try:
            self.driver.hide_keyboard()
        except Exception:
            pass

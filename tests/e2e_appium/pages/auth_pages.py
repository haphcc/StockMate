"""Page Objects for Login and Register screens."""

from .base_page import BasePage


class LoginPage(BasePage):
    EMAIL_INPUT = BasePage.by_res_id("login_email_input")
    PASSWORD_INPUT = BasePage.by_res_id("login_password_input")
    SUBMIT_BTN = BasePage.by_res_id("login_submit_btn")
    REGISTER_LINK = BasePage.by_res_id("login_register_link")
    LANG_VI = BasePage.by_res_id("lang_opt_vi")
    LANG_EN = BasePage.by_res_id("lang_opt_en")

    def is_loaded(self, timeout: int = 40) -> bool:
        return self.exists(self.SUBMIT_BTN, timeout=timeout)

    def login(self, email: str, password: str) -> None:
        self.type_text(self.EMAIL_INPUT, email)
        self.type_text(self.PASSWORD_INPUT, password)
        self.hide_keyboard_safe()
        self.click(self.SUBMIT_BTN)

    def go_to_register(self) -> None:
        self.click(self.REGISTER_LINK)

    def switch_to_en(self) -> None:
        self.click(self.LANG_EN)

    def switch_to_vi(self) -> None:
        self.click(self.LANG_VI)


class RegisterPage(BasePage):
    FULLNAME_INPUT = BasePage.by_res_id("reg_fullname_input")
    EMAIL_INPUT = BasePage.by_res_id("reg_email_input")
    PHONE_INPUT = BasePage.by_res_id("reg_phone_input")
    PASSWORD_INPUT = BasePage.by_res_id("reg_password_input")
    CONFIRM_PASSWORD_INPUT = BasePage.by_res_id("reg_confirm_password_input")
    SUBMIT_BTN = BasePage.by_res_id("reg_submit_btn")

    def register(
        self,
        full_name: str,
        email: str,
        phone: str,
        password: str,
        confirm_password: str | None = None,
    ) -> None:
        self.type_text(self.FULLNAME_INPUT, full_name)
        self.type_text(self.EMAIL_INPUT, email)
        self.type_text(self.PHONE_INPUT, phone)
        self.type_text(self.PASSWORD_INPUT, password)
        self.type_text(self.CONFIRM_PASSWORD_INPUT, confirm_password or password)
        self.hide_keyboard_safe()
        self.click(self.SUBMIT_BTN)

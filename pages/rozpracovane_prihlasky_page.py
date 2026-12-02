import re
from playwright.sync_api import Page, expect
from pages.base_page import BasePage


class RozpracovanePrihlasky(BasePage):
    def __init__(self, page: Page):
        super().__init__(page)
        self.zoznam = self.page.locator("#rozpracovane-prihlasky")
        self.akcie_riadkov = self.zoznam.get_by_role("button", name="Vybrať")
        self.vyhladavanie = self.zoznam.get_by_role("textbox", name="Vyhľadávanie v meno a priezvisko")
        self.aktualny_krok = self.page.locator(".header-krok .krok-cislo")
        self.nadpis_kroku = self.page.locator("main").get_by_role("heading", level=1)

    def zavriet_prihlasku(self):
        self._safe_click(
            self.page.locator("button.header-zavriet"),
            "Zavrieť prihlášku"
        )
        self._safe_click(
            self.page.locator(".confirm-modal")
            .filter(has_text="Zatvorenie prihlášky")
            .get_by_role("button", name="Potvrdiť"),
            "Potvrdiť zatvorenie prihlášky"
        )
        expect(self.page, "Po zatvorení prihlášky sa neotvorila stránka riaditeľa.").to_have_url(
            re.compile(r".*/Riaditel$"), timeout=60000
        )
        self._expect_contains_text(
            self.page.get_by_role("status").filter(has_text="Úspešne sme uložili údaje prihlášky"),
            "Úspešne sme uložili údaje prihlášky",
            "Po zatvorení prihlášky sa nezobrazila hláška o uložení."
        )
        self.page.wait_for_load_state("networkidle")

    def vyhladaj(self, meno: str, priezvisko: str):
        self._safe_click(
            self.page.get_by_role("button", name="Prejsť na zoznam rozpracovaných prihlášok"),
            "Prejsť na zoznam rozpracovaných prihlášok"
        )
        expect(
            self.page.get_by_role("button", name="Rozpracované prihlášky"),
            "Zoznam rozpracovaných prihlášok sa neotvoril."
        ).to_have_attribute("aria-pressed", "true")
        self._expect_visible(
            self.zoznam.get_by_role("navigation", name="Stránkovanie").get_by_text("výsledkov"),
            "Zoznam rozpracovaných prihlášok sa nenačítal."
        )
        self._safe_fill(
            self.vyhladavanie,
            f"{meno} {priezvisko}",
            "Vyhľadávanie v rozpracovaných prihláškach"
        )
        self._safe_click(
            self.zoznam.get_by_role("button", name="Hľadať", exact=True),
            "Hľadať"
        )

    def upravit(self):
        self._safe_click(self.akcie_riadkov, "Vybrať")
        self._safe_click(
            self.page.get_by_role("button", name="Upraviť"),
            "Upraviť rozpracovanú prihlášku"
        )

    def zrusit(self):
        self._safe_click(self.akcie_riadkov, "Vybrať")
        self._safe_click(
            self.page.get_by_role("button", name="Zrušiť"),
            "Zrušiť rozpracovanú prihlášku"
        )
        self._safe_click(
            self.page.locator(".confirm-modal")
            .filter(has_text="Zrušiť rozpracovanú prihlášku")
            .get_by_role("button", name="Áno, zrušiť"),
            "Áno, zrušiť"
        )

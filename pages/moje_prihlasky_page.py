import re
from playwright.sync_api import Page, Locator, expect
from pages.base_page import BasePage


class MojePrihlasky(BasePage):
    def __init__(self, page: Page):
        super().__init__(page)
        self.zoznam = self.page.locator("#moje-prihlasky")
        self.detail = self.page.locator("#sub-detail-prihlasky")
        self.aktualny_krok = self.page.locator(".header-krok .krok-cislo")
        self.nadpis_kroku = self.page.locator("main").get_by_role("heading", level=1)
        self.upravit_sekcie = self.page.get_by_role("link", name=re.compile(r"^Upraviť – "))
        self.modal_uprava = self.page.locator(".confirm-modal").filter(has_text="Úprava údajov na prihláške")
        self.modal_zatvorenie = self.page.locator(".confirm-modal").filter(has_text="Zatvorenie prihlášky")

    def detail_prihlasky(self, meno: str) -> Locator:
        return self.zoznam.get_by_role("button", name=f"Detail prihlášky – {meno}, identifikátor")

    def pokracovat_v_podani(self, meno: str) -> Locator:
        return self.zoznam.get_by_role("link", name=f"Pokračovať v podaní prihlášky – {meno}, identifikátor")

    @staticmethod
    def identifikator(akcia: Locator) -> str:
        expect(akcia).to_be_visible()
        return re.search(r"identifikátor (P-\S+)", akcia.get_attribute("aria-label") or akcia.text_content()).group(1)

    def otvor_detail(self, meno: str):
        self._safe_click(self.detail_prihlasky(meno), f"Detail prihlášky – {meno}")
        self._expect_visible(
            self.page.get_by_role("heading", name="Všeobecné informácie"),
            "Neotvoril sa detail prihlášky."
        )

    def upravit_sekciu(self, sekcia: str):
        self._safe_click(
            self.page.get_by_role("link", name=f"Upraviť – {sekcia}"),
            f"Upraviť – {sekcia}"
        )

    def pokracovat_v_zmene_udajov(self):
        self._safe_click(
            self.modal_uprava.get_by_role("button", name="Pokračovať v zmene údajov"),
            "Pokračovať v zmene údajov"
        )

    def zavriet_prihlasku(self):
        self._safe_click(self.page.locator("button.header-zavriet"), "Zavrieť prihlášku")

    def potvrdit_zatvorenie(self):
        self._safe_click(
            self.modal_zatvorenie.get_by_role("button", name="Potvrdiť"),
            "Potvrdiť zatvorenie prihlášky"
        )
        expect(self.page, "Po zatvorení prihlášky sa neotvorila stránka Moje prihlášky.").to_have_url(
            re.compile(r".*/Prihlasky"), timeout=60000
        )

    def prepni_zobrazit_stornovane(self, zobrazit: bool):
        checkbox = self.zoznam.get_by_role("checkbox", name="Zobraziť stornované")
        self._safe_click(self.zoznam.get_by_text("Zobraziť stornované", exact=True), "Zobraziť stornované")
        if zobrazit:
            expect(checkbox, "Checkbox Zobraziť stornované sa nezaškrtol.").to_be_checked()
        else:
            expect(checkbox, "Checkbox Zobraziť stornované sa neodškrtol.").not_to_be_checked()

    def spat(self):
        self._safe_click(self.page.get_by_role("link", name="Späť"), "Späť")
        expect(self.page, "Po kliknutí na Späť sa neotvorila stránka Moje prihlášky.").to_have_url(
            re.compile(r".*/Prihlasky"), timeout=60000
        )

    def pokracovat(self, meno: str):
        self._safe_click(self.pokracovat_v_podani(meno), f"Pokračovať v podaní prihlášky – {meno}")

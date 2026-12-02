import os
import pytest
import utils.data_helper as Data
from playwright.sync_api import Page, expect

from pages.login_page import LoginPage
from pages.papierova_prihlaska_ZS_page import PapierovaPrihlaskaZS
from pages.rozpracovane_prihlasky_page import RozpracovanePrihlasky


username = os.getenv("EPRIHLASKY_RIADITEL_USERNAME")
password = os.getenv("EPRIHLASKY_RIADITEL_PASSWORD")

KROK_ZATVORENIA = "4"
# Portál otvorí posledný krok s vyplnenými povinnými údajmi (krok 4 je pri zatvorení prázdny).
KROK_PO_OTVORENI = "3"
NADPIS_PO_OTVORENI = "Vybrať školy"


@pytest.mark.regres1kolo
@pytest.mark.regres2kolo
def test_rozpracovana_prihlaska_ZS(page: Page) -> None:
    data = Data.generate_unique_person(min_age=6, max_age=8)
    login = LoginPage(page)
    prihlaska = PapierovaPrihlaskaZS(page)
    rozpracovane = RozpracovanePrihlasky(page)

    login.login_as_riaditel(username, password, "910021625")
    prihlaska.click_on_pridaj_prihlasku()
    prihlaska.step_1_osobne_udaje(data.meno, data.priezvisko, data.rodne_cislo)
    prihlaska.step_2_SVVP()

    expect(rozpracovane.aktualny_krok, "Prihláška nie je na 4. kroku.").to_have_text(KROK_ZATVORENIA)
    rozpracovane.zavriet_prihlasku()

    rozpracovane.vyhladaj(data.meno, data.priezvisko)
    expect(rozpracovane.akcie_riadkov, "Rozpracovaná prihláška sa nenašla v zozname.").to_have_count(1)
    expect(rozpracovane.zoznam, "V zozname chýba dieťa z rozpracovanej prihlášky.").to_contain_text(
        f"{data.priezvisko} {data.meno}"
    )
    expect(rozpracovane.zoznam, "Prihláška nie je v stave Rozpracovaná.").to_contain_text("Rozpracovaná")

    rozpracovane.upravit()
    expect(rozpracovane.aktualny_krok, "Prihláška sa neotvorila na poslednom vyplnenom kroku.").to_have_text(KROK_PO_OTVORENI)
    expect(rozpracovane.nadpis_kroku, "Po otvorení prihlášky sa zobrazil iný krok.").to_have_text(NADPIS_PO_OTVORENI)
    rozpracovane.zavriet_prihlasku()

    rozpracovane.vyhladaj(data.meno, data.priezvisko)
    expect(rozpracovane.akcie_riadkov, "Rozpracovaná prihláška sa nenašla v zozname pred zrušením.").to_have_count(1)
    rozpracovane.zrusit()
    expect(rozpracovane.akcie_riadkov, "Rozpracovaná prihláška ostala v zozname po zrušení.").to_have_count(0)
    expect(rozpracovane.zoznam, "Dieťa zo zrušenej prihlášky sa stále zobrazuje v zozname.").not_to_contain_text(
        f"{data.priezvisko} {data.meno}"
    )

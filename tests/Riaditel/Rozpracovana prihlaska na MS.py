import os
import pytest
import utils.data_helper as Data
from utils.helpers import Helper
from playwright.sync_api import Page, expect

from pages.login_page import LoginPage
from pages.papierova_prihlaska_MS_page import PapierovaPrihlaskaMS
from pages.rozpracovane_prihlasky_page import RozpracovanePrihlasky


username = os.getenv("EPRIHLASKY_RIADITEL_USERNAME")
password = os.getenv("EPRIHLASKY_RIADITEL_PASSWORD")

KROK_ZATVORENIA = "7"


@pytest.mark.regres1kolo
@pytest.mark.regres2kolo
def test_rozpracovana_prihlaska_MS(page: Page) -> None:
    data = Data.generate_unique_person(min_age=4, max_age=5)
    login = LoginPage(page)
    prihlaska = PapierovaPrihlaskaMS(page)
    rozpracovane = RozpracovanePrihlasky(page)
    den, mesiac, rok = Helper().aktualny_datum()

    login.login_as_riaditel(username, password, "910021626")
    prihlaska.click_on_pridaj_prihlasku()
    prihlaska.step_1_osobne_udaje(data.meno, data.priezvisko, data.rodne_cislo)
    prihlaska.step_2_SVVP()
    prihlaska.step_3_vyber_skoly()
    prihlaska.step_4_ZZ()
    prihlaska.step_5_prilohy()
    prihlaska.step_6_ostatne_udaje(den, mesiac, rok)

    expect(rozpracovane.aktualny_krok, "Prihláška nie je na kroku Súhrnný prehľad.").to_have_text(KROK_ZATVORENIA)
    nadpis_kroku = rozpracovane.nadpis_kroku.inner_text()
    rozpracovane.zavriet_prihlasku()

    rozpracovane.vyhladaj(data.meno, data.priezvisko)
    expect(rozpracovane.akcie_riadkov, "Rozpracovaná prihláška sa nenašla v zozname.").to_have_count(1)
    expect(rozpracovane.zoznam, "V zozname chýba dieťa z rozpracovanej prihlášky.").to_contain_text(
        f"{data.priezvisko} {data.meno}"
    )
    expect(rozpracovane.zoznam, "Prihláška nie je v stave Rozpracovaná.").to_contain_text("Rozpracovaná")

    rozpracovane.upravit()
    expect(rozpracovane.aktualny_krok, "Prihláška sa neotvorila na naposledy otvorenom kroku.").to_have_text(KROK_ZATVORENIA)
    expect(rozpracovane.nadpis_kroku, "Po otvorení prihlášky sa zobrazil iný krok.").to_have_text(nadpis_kroku)
    rozpracovane.zavriet_prihlasku()

    rozpracovane.vyhladaj(data.meno, data.priezvisko)
    expect(rozpracovane.akcie_riadkov, "Rozpracovaná prihláška sa nenašla v zozname pred zrušením.").to_have_count(1)
    rozpracovane.zrusit()
    expect(rozpracovane.akcie_riadkov, "Rozpracovaná prihláška ostala v zozname po zrušení.").to_have_count(0)
    expect(rozpracovane.zoznam, "Dieťa zo zrušenej prihlášky sa stále zobrazuje v zozname.").not_to_contain_text(
        f"{data.priezvisko} {data.meno}"
    )

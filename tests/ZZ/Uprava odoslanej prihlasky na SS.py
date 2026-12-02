import os
import re
import pytest
import utils.data_helper as Data
from playwright.sync_api import Page, expect

from pages.login_page import LoginPage
from pages.prihlaska_SS_page import PrihlaskaSS
from pages.moje_prihlasky_page import MojePrihlasky


username = os.getenv("EPRIHLASKY_ZZ_USERNAME")
password = os.getenv("EPRIHLASKY_ZZ_PASSWORD")

NOVA_SUTAZ = "Súťaž v programovaní"
PRILOHA_NOVA_SUTAZ = f"Olympiáda / súťaž: {NOVA_SUTAZ}"
PRILOHA_ZDRAVOTNA_SPOSOBILOST = "Potvrdenie o zdravotnej spôsobilosti (stredná škola)"


def _v_karte(identifikator: str, text: str) -> re.Pattern:
    # Text musí byť v tej istej karte, nesmie prejsť do ďalšej prihlášky v zozname.
    return re.compile(rf"{identifikator}(?:(?!Identifikátor prihlášky)[\s\S])*{text}")


def _odosli_prihlasku(page: Page, prihlaska: PrihlaskaSS) -> str:
    prihlaska.click_on_odoslat_prihlasku()
    prihlaska.click_on_potvrdit_odoslanie()
    expect(page, "Po odoslaní sa neotvorila stránka Prihláška odoslaná.").to_have_url(
        re.compile(r".*/Prihlaska-odoslana.*"), timeout=60000
    )
    expect(page.locator("h1"), "Nezobrazila sa hláška o úspešnom odoslaní.").to_contain_text(
        "Prihláška bola úspešne odoslaná!"
    )
    hlaska = page.locator("main")
    expect(hlaska, "Na stránke po odoslaní chýba číslo prihlášky.").to_contain_text(
        re.compile(r"Prihlášku č\.\s*P-\d{4}-\d+")
    )
    expect(hlaska, "Na stránke po odoslaní ostali nenahradené premenné.").not_to_contain_text("$")
    odoslane_id = re.search(r"Prihlášku č\.\s*(P-\d{4}-\d+)", hlaska.inner_text()).group(1)
    prihlaska.click_on_prejst_na_prihlasky()
    expect(page, "Neotvorila sa stránka Moje prihlášky.").to_have_url(re.compile(r".*/Prihlasky.*"), timeout=60000)
    return odoslane_id


@pytest.mark.regres1kolo
def test_uprava_odoslanej_prihlasky_na_SS_1_kolo(page: Page) -> None:
    data = Data.generate_unique_person(min_age=15, max_age=17)
    meno = f"{data.meno} {data.priezvisko}"
    prihlaska = PrihlaskaSS(page)
    moje = MojePrihlasky(page)

    # Vstupná podmienka: odoslaná prihláška v stave Pripravená (príchod zo ZŠ na Slovensku).
    LoginPage(page).login_as_zakonny_zastupca(username, password)
    prihlaska.click_on_vytvorit_prihlasku_1_kolo()
    prihlaska.pridat_dieta(data.meno, data.priezvisko, data.rodne_cislo)
    prihlaska.step_1_vyber_ziaka()
    prihlaska.step_2_SVVP()
    prihlaska.step_3_vyber_skoly_1_kolo("škola pre AT")
    prihlaska.step_4_ZZ()
    prihlaska.step_5_ziak_navsteva_ZS_na_Slovensku()
    prihlaska.step_6_znamky()
    prihlaska.step_7_sutaze()
    prihlaska.step_8_prilohy_ZS_na_Slovensku()
    odoslane_id = _odosli_prihlasku(page, prihlaska)

    povodne_id = moje.identifikator(moje.detail_prihlasky(meno))
    assert odoslane_id == povodne_id, f"Po odoslaní sa zobrazilo číslo {odoslane_id}, v zozname je {povodne_id}."
    expect(moje.zoznam, "Odoslaná prihláška nie je v stave Pripravená.").to_contain_text(
        _v_karte(povodne_id, "Pripravená")
    )

    # Detail odoslanej prihlášky
    moje.otvor_detail(meno)
    expect(
        page.get_by_role("status").filter(
            has_text="Úpravou prihlášky bude vytvorená nová prihláška s novým ID v stave Rozpracovaná."
        ),
        "Na detaile chýba banner o úprave prihlášky."
    ).to_be_visible()
    expect(moje.detail.locator(".prihlaskaIdentifikator"), "Detail nepatrí odoslanej prihláške.").to_have_text(povodne_id)
    expect(moje.upravit_sekcie, "Na detaile chýbajú tlačidlá Upraviť.").not_to_have_count(0)
    expect(
        moje.upravit_sekcie.and_(page.locator("[aria-disabled='true']")),
        "Niektoré tlačidlo Upraviť nie je aktívne."
    ).to_have_count(0)
    expect(
        page.get_by_role("link", name="Upraviť – Všeobecné informácie"),
        "Všeobecné informácie nemajú mať tlačidlo Upraviť."
    ).to_have_count(0)

    # Úprava sekcie Súťaže
    moje.upravit_sekciu("Súťaže")
    expect(moje.modal_uprava, "Nezobrazilo sa okno Úprava údajov na prihláške.").to_be_visible()
    expect(moje.modal_uprava.get_by_role("button", name="Ponechať bez zmeny")).to_be_visible()
    expect(moje.modal_uprava.get_by_role("button", name="Pokračovať v zmene údajov")).to_be_visible()
    moje.pokracovat_v_zmene_udajov()
    expect(moje.aktualny_krok, "Prihláška sa neotvorila na kroku 7/9.").to_have_text("7")
    expect(moje.nadpis_kroku, "Neotvoril sa krok Súťaže.").to_contain_text("Súťaže")

    prihlaska.pridat_sutaz(NOVA_SUTAZ)
    expect(page.get_by_role("table", name="Súťaže"), "Nová súťaž sa nepridala.").to_contain_text(NOVA_SUTAZ)
    prihlaska._click_dalej("Ďalej - súťaže")
    expect(moje.aktualny_krok, "Po súťažiach sa neotvoril krok 8/9.").to_have_text("8")
    expect(moje.nadpis_kroku, "Neotvoril sa krok Pridať prílohy.").to_contain_text("Pridať prílohy")

    # Zatvorenie rozpracovanej verzie
    moje.zavriet_prihlasku()
    expect(moje.modal_zatvorenie, "Nezobrazilo sa okno Zatvorenie prihlášky.").to_contain_text(
        "Po zatvorení sa prihláška uloží so stavom Rozpracovaná"
    )
    expect(moje.modal_zatvorenie.get_by_role("button", name="Zrušiť")).to_be_visible()
    expect(moje.modal_zatvorenie.get_by_role("button", name="Potvrdiť")).to_be_visible()
    moje.potvrdit_zatvorenie()

    nove_id = moje.identifikator(moje.pokracovat_v_podani(meno))
    assert nove_id != povodne_id, f"Upravená prihláška nemá nové ID (ostalo {povodne_id})."
    expect(moje.zoznam, "Upravená prihláška nie je v stave Rozpracovaná.").to_contain_text(
        _v_karte(nove_id, "Rozpracovaná")
    )
    expect(moje.detail_prihlasky(meno), "Pôvodná prihláška sa stále zobrazuje medzi aktuálnymi.").to_have_count(0)

    # Stornovaná pôvodná prihláška
    moje.prepni_zobrazit_stornovane(True)
    expect(moje.detail_prihlasky(meno), "Pôvodná prihláška sa nezobrazila medzi stornovanými.").to_have_count(1)
    assert moje.identifikator(moje.detail_prihlasky(meno)) == povodne_id, "Stornovaná prihláška má iné ID."
    expect(moje.zoznam, "Stornovaná prihláška neodkazuje na nasledujúcu verziu.").to_contain_text(
        _v_karte(povodne_id, rf"Nasledujúca verzia prihlášky:\s*{nove_id}")
    )

    moje.otvor_detail(meno)
    expect(page.get_by_role("heading", level=1), "Detail nie je označený ako stornovaný.").to_contain_text("Stornovaná")
    expect(moje.detail.locator(".nasledujucaVerziaPrihlasky"), "V detaile chýba ID nasledujúcej verzie.").to_have_text(nove_id)
    expect(moje.upravit_sekcie, "Stornovaná prihláška sa nemá dať upravovať.").to_have_count(0)
    expect(page.locator("button.btn-odoslat-prihlasku:visible"), "Stornovanú prihlášku sa nemá dať odoslať.").to_have_count(0)
    moje.spat()

    moje.prepni_zobrazit_stornovane(False)
    expect(moje.pokracovat_v_podani(meno), "Medzi aktuálnymi chýba rozpracovaná verzia.").to_be_visible()
    expect(moje.detail_prihlasky(meno), "Stornovaná prihláška sa zobrazuje medzi aktuálnymi.").to_have_count(0)

    # Dokončenie a odoslanie upravenej prihlášky
    moje.pokracovat(meno)
    expect(moje.aktualny_krok, "Rozpracovaná prihláška sa neotvorila na kroku 8/9.").to_have_text("8")
    prihlaska.nahraj_prilohu(PRILOHA_NOVA_SUTAZ)
    prihlaska.nahraj_prilohu(PRILOHA_ZDRAVOTNA_SPOSOBILOST)
    prihlaska._click_dalej("Ďalej - prílohy")
    expect(page.locator("#sutaze-suhrn"), "V súhrne chýba nová súťaž.").to_contain_text(NOVA_SUTAZ)
    assert _odosli_prihlasku(page, prihlaska) == nove_id, "Po odoslaní upravenej prihlášky sa zobrazilo iné číslo."

    assert moje.identifikator(moje.detail_prihlasky(meno)) == nove_id, "Odoslaná prihláška nemá nové ID."
    expect(moje.zoznam, "Odoslaná prihláška neodkazuje na predchádzajúcu verziu.").to_contain_text(
        _v_karte(nove_id, rf"Predchádzajúca verzia prihlášky:\s*{povodne_id}")
    )

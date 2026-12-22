from importlib.metadata import entry_points

import pytest
import wwft.packs
from wwft.extraction import extract
from wwft.extraction.contract import contract_type, conversion_prospect
from wwft.jobs import phrase_work_mode
from wwft.packs import load_pack

import wwft_market_it

# The renewal, choice and own-hiring rules read top-level keys that wwft's market API 1.1 adds; 1.0 ignores
# them, so their cases run only there.
API = tuple(int(part) for part in getattr(wwft.packs, "MARKET_API", "1.0").split("."))
needs_rules = pytest.mark.skipif(API < (1, 1), reason="the rule is in wwft's market API 1.1")


def test_the_entry_point_loads_the_pack():
    # wwft before 0.1.1 still registers its own it pack beside this one.
    (entry,) = (e for e in entry_points(group="wwft.markets", name="it") if e.module == "wwft_market_it")
    assert entry.load() is wwft_market_it.pack


def test_the_pack_validates_in_wwft():
    pack = load_pack("it")
    assert (pack.id, pack.name, pack.country) == ("it", "Italy", "IT")
    assert pack.municipalities and pack.provinces and pack.role_families


def test_the_pack_declares_its_market_api_range():
    (entry,) = entry_points(group="wwft.market_api", name="it")
    assert entry.value == ">=1.0,<2"


def mode(text: str) -> str:
    return phrase_work_mode("Sviluppatore", text, load_pack("it").work_mode_phrases)[0]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Potrai lavorare da casa.", "remote"),
        ("Da lunedì lavorerai da casa.", "remote"),
        ("Potrai lavorare da casa due giorni a settimana.", "hybrid"),
        ("Si può lavorare da casa due volte a settimana.", "hybrid"),
        ("Lavorerai da casa, con una volta al mese in sede.", "hybrid"),
        ("Smart working tre volte alla settimana.", "hybrid"),
        ("Smart working una volta a settimana.", "hybrid"),
        ("Smart working una volta alla settimana.", "hybrid"),
        ("Smart working due volte al mese.", "hybrid"),
        ("Smart working, una volta superato il periodo di prova.", "remote"),
        ("Non è possibile lavorare da casa.", "unknown"),
        ("Ordina comodamente da casa.", "unknown"),
        # "lavoro da casa" is no remote phrase: it also names a commute.
        ("Serve l'auto per il tragitto lavoro da casa.", "unknown"),
        ("Il lavoro da casa non è previsto.", "unknown"),
    ],
)
def test_working_from_home_is_remote_unless_a_share_is_stated(text, expected):
    assert mode(text) == expected


@needs_rules
@pytest.mark.parametrize(
    "text",
    [
        "Scegli se stare da casa, in ufficio o in modalità ibrida.",
        "Si lavora in ufficio, da casa o in modalità ibrida.",
        "Collabori da casa, dall'ufficio o in modalità ibrida.",
        "Scegli tu: da casa, in sede o in forma ibrida.",
        "Da casa, in ufficio o ibrido: decidi tu.",
        "Lavori da casa, in ufficio oppure in modalità ibrida.",
        "Puoi operare da remoto, in ufficio o in modalità ibrida.",
        "Modalità a scelta: full remote, ibrido o in ufficio.",
        "Da casa, in ufficio o in modalita' ibrida, come preferisci.",
    ],
)
def test_a_choice_of_home_office_and_hybrid_is_remote(text):
    assert mode(text) == "remote"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Ibrido: 3 giorni da casa e 2 in ufficio.", "hybrid"),
        ("Modalità ibrida, 2 giorni da casa o in ufficio a scelta.", "hybrid"),
        ("Da casa, in ufficio e in modalità ibrida.", "hybrid"),
        ("Da casa o in ufficio, a scelta.", "unknown"),
        ("Ufficio in sede a Torino, raggiungibile da casa in metro.", "unknown"),
        ("Non si lavora da casa, ma in ufficio o in modalità ibrida.", "hybrid"),
        ("Modalità ibrida, in ufficio o da casa secondo calendario.", "hybrid"),
        ("Si lavora in sede, da casa o ibrido 2 giorni a settimana.", "hybrid"),
    ],
)
def test_no_choice_without_three_options_joined_by_or(text, expected):
    assert mode(text) == expected


def kinds(text: str) -> list[str]:
    return [contract.value for contract in contract_type(text)]


@needs_rules
@pytest.mark.parametrize(
    "text",
    [
        "Tempo determinato di 6 mesi, con possibilità di rinnovo a tempo indeterminato.",
        "Contratto a tempo determinato e possibile rinnovo a tempo indeterminato.",
        "Tempo determinato con possibilità di rinnovo e poi assunzione a tempo indeterminato.",
    ],
)
def test_a_renewal_to_permanent_is_a_conversion_not_a_permanent_job(text):
    assert (kinds(text), bool(conversion_prospect(text))) == (["fixed_term"], True)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Tempo determinato di 3 mesi con possibilità di rinnovo.", ["fixed_term"]),
        ("Possibilità di rinnovo del contratto a tempo determinato.", ["fixed_term"]),
        ("Possibilità di rinnovo: contratto a tempo determinato di 12 mesi.", ["fixed_term"]),
        ("Durata 3 mesi con possibilità di rinnovo, contratto a tempo determinato.", ["fixed_term"]),
        ("Contratto stagionale senza possibilità di rinnovo.", ["seasonal"]),
        ("Contratto in somministrazione di un mese con possibilità di rinnovo.", ["agency_temp"]),
        ("Contratto a tempo indeterminato e rinnovo delle certificazioni a carico nostro.", ["permanent"]),
        ("In rinnovo dei suoi vecchi macchinari, la ditta assume a tempo indeterminato.", ["permanent"]),
        ("Non è prevista la possibilità di rinnovo.", []),
    ],
)
def test_a_renewal_without_permanent_wording_after_it_is_no_conversion(text, expected):
    assert (kinds(text), conversion_prospect(text)) == (expected, None)


@needs_rules
@pytest.mark.parametrize(
    "text",
    [
        "Contratto stagionale, escluso il rinnovo a tempo indeterminato.",
        "Contratto stagionale senza possibilità di rinnovo a tempo indeterminato.",
    ],
)
def test_a_negated_renewal_is_no_conversion_and_no_permanent_job(text):
    assert (kinds(text), conversion_prospect(text)) == (["seasonal"], None)


def parties(text: str) -> tuple[str | None, str | None]:
    found = extract({"title": "Recruiter", "company": "Adecco Italia", "description": text})
    return (
        found.employer.value if found.employer else None,
        found.agency_name.value if found.agency_name else None,
    )


@needs_rules
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Entra nel nostro team come recruiter.", ("Adecco Italia", None)),
        ("Cerchiamo un magazziniere. Colloqui presso la nostra sede di Bologna.", (None, "Adecco Italia")),
        ("Per azienda cliente cerchiamo un magazziniere. Entra nel nostro team!", (None, "Adecco Italia")),
        ("Il nostro cliente cerca un buyer da inserire presso la nostra sede.", (None, "Adecco Italia")),
        ("Cerchiamo un magazziniere per turni in fabbrica.", (None, "Adecco Italia")),
    ],
)
def test_an_agency_hiring_for_itself_is_the_employer_unless_a_client_is_cued(text, expected):
    assert parties(text) == expected

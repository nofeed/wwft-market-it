from importlib.metadata import entry_points

import pytest
from wwft.extraction.contract import contract_type
from wwft.jobs import phrase_work_mode
from wwft.packs import load_pack

import wwft_market_it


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


@pytest.mark.parametrize(
    ("text", "mode"),
    [
        ("Potrai lavorare da casa.", "remote"),
        ("Potrai lavorare da casa due giorni a settimana.", "hybrid"),
        ("Scegli tu: da casa, in ufficio o in modalità ibrida.", "remote"),
        ("Ordina comodamente da casa.", "unknown"),
    ],
)
def test_working_from_home_is_remote_unless_days_are_stated(text, mode):
    assert phrase_work_mode("Sviluppatore", text, load_pack("it").work_mode_phrases)[0] == mode


def test_a_renewal_to_permanent_is_not_a_permanent_job():
    text = "Contratto a tempo determinato di 6 mesi, con possibilità di rinnovo a tempo indeterminato."
    assert [c.value for c in contract_type(text)] == ["fixed_term"]


def test_own_hiring_phrases_sit_beside_the_agency_phrases():
    data = wwft_market_it.pack()
    assert data["own_hiring_phrases"] == ["entra nel nostro team", "la nostra sede"]
    assert not set(data["own_hiring_phrases"]) & set(data["agency_phrases"])

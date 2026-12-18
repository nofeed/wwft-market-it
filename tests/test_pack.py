from importlib.metadata import entry_points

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

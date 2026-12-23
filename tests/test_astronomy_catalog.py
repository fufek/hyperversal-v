from hv5.astronomy.catalog import load_registry, search_facilities


def test_registry_has_unique_ids_and_both_observatory_types():
    data = load_registry()
    facilities = data["facilities"]
    ids = [item["id"] for item in facilities]
    assert len(ids) >= 35
    assert len(ids) == len(set(ids))
    assert {item["kind"] for item in facilities} == {"space", "ground"}


def test_search_finds_major_space_and_ground_observatories():
    assert any(item["id"] == "jwst" for item in search_facilities("James Webb"))
    assert any(item["id"] == "alma" for item in search_facilities("ALMA"))
    assert any(item["id"] == "vlt" for item in search_facilities("Very Large Telescope"))


def test_filter_by_wavelength_and_kind():
    radio = search_facilities(kind="ground", wavelength="radio")
    assert radio
    assert all(item["kind"] == "ground" and "radio" in item["wavelengths"] for item in radio)


def test_archive_links_and_products_are_present():
    for item in load_registry()["facilities"]:
        assert item["archive"]
        assert item["archive_url"].startswith("https://")
        assert item["products"]

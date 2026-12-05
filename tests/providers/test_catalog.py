"""Tests für den Provider-Katalog."""

from __future__ import annotations

from providers.catalog import (
    AUTHORIZED_PROVIDER_IDS,
    PROVIDER_SPECS,
    catalog_view,
    get_spec,
    list_specs,
)


def test_all_nine_authorized_launchers_are_catalogued():
    assert len(AUTHORIZED_PROVIDER_IDS) == 9
    for provider_id in AUTHORIZED_PROVIDER_IDS:
        assert provider_id in PROVIDER_SPECS


def test_nvidia_stays_first_for_backwards_compatibility():
    assert next(iter(PROVIDER_SPECS)) == "nvidia_nim"


def test_every_spec_has_https_base_url_and_known_protocol():
    for spec in PROVIDER_SPECS.values():
        if spec.provider_id == "omniroute":
            assert spec.base_url == "http://localhost:20128/v1"
        else:
            assert spec.base_url.startswith("https://")
        assert spec.protocol in {"openai", "anthropic"}


def test_catalog_view_marks_authorized_and_requires_key():
    view = {entry["provider_id"]: entry for entry in catalog_view()}

    assert view["groq"]["authorized"] is True
    assert view["groq"]["requires_api_key"] is True
    assert "api_key" not in view["groq"]


def test_get_spec_unknown_provider_raises():
    try:
        get_spec("does-not-exist")
    except KeyError:
        pass
    else:  # pragma: no cover - Fehlerfall
        raise AssertionError("KeyError erwartet")


def test_list_specs_filters_by_protocol():
    anthropic = list_specs(protocol="anthropic")

    assert [spec.provider_id for spec in anthropic] == ["nara"]

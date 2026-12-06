import httpx
import pytest
from providers.catalog import OVHCLOUD_ANONYMOUS_BASE_URL, OVHCLOUD_ANONYMOUS_MODEL
from providers.ovhcloud import OVHcloudAnonymousAdapter


def test_anonymous_ovh_catalog_exposes_only_the_supported_unbilled_route():
    def catalog(request):
        assert "Authorization" not in request.headers
        assert request.url.path == "/v1/models"
        return httpx.Response(200, json={"data": [
            {"id": OVHCLOUD_ANONYMOUS_MODEL, "pricing": {"prompt": "1", "completion": "2"}},
            {"id": "unverified-model", "pricing": {"prompt": "0", "completion": "0"}},
        ]})

    adapter = OVHcloudAnonymousAdapter(
        provider_id="ovhcloud_free", display_name="OVHcloud Anonymous",
        base_url=OVHCLOUD_ANONYMOUS_BASE_URL, api_key="", transport=httpx.MockTransport(catalog),
    )
    try:
        model, = adapter.list_models()
        assert model.model_id == OVHCLOUD_ANONYMOUS_MODEL
        assert "pricing" not in model.metadata
        assert model.metadata["authenticated_pricing"]["prompt"] == "1"
    finally:
        adapter.close()
    with pytest.raises(ValueError, match="empty API key"):
        OVHcloudAnonymousAdapter(base_url=OVHCLOUD_ANONYMOUS_BASE_URL, api_key="fixture")

"""Use the documented anonymous OVHcloud route independently of paid accounts."""

from dataclasses import replace

from providers.base import ModelInfo
from providers.catalog import DOCUMENTED_FREE_MODELS, OVHCLOUD_ANONYMOUS_BASE_URL
from providers.openai_compat import OpenAICompatibleAdapter


class OVHcloudAnonymousAdapter(OpenAICompatibleAdapter):
    def __init__(self, *, base_url: str, api_key: str, **options) -> None:
        if api_key or base_url.rstrip("/") != OVHCLOUD_ANONYMOUS_BASE_URL:
            raise ValueError("OVHcloud Anonymous requires the official endpoint and an empty API key.")
        super().__init__(base_url=base_url, api_key="", **options)

    def list_models(self) -> list[ModelInfo]:
        supported = DOCUMENTED_FREE_MODELS[self.provider_id]
        # OVHcloud publishes billing prices for authenticated calls in the shared catalog.
        return [
            replace(model, metadata={
                **{key: value for key, value in model.metadata.items() if key != "pricing"},
                "authenticated_pricing": model.metadata.get("pricing"),
            })
            for model in super().list_models()
            if model.model_id in supported
        ]

"""Use the authenticated OmniRoute compatibility catalog on loopback."""

import time

from providers.base import ModelInfo, ProviderHTTPError
from providers.openai_compat import OpenAICompatibleAdapter


class OmniRouteAdapter(OpenAICompatibleAdapter):
    def list_models(self) -> list[ModelInfo]:
        for delay in (0.25, 1.0):
            try:
                return super().list_models(query={"prefix": "alias"})
            except ProviderHTTPError as error:
                if error.status_code != 503:
                    raise
                time.sleep(delay)
        return super().list_models(query={"prefix": "alias"})

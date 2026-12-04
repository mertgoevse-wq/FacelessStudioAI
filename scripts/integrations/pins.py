"""Single source of truth for pinned upstream revisions."""

from __future__ import annotations

REA_URL = "https://github.com/JuneYaooo/rea-video"
REA_COMMIT = "601e82b76234690de3101fcf8d43d01956cea1e3"
CAPSULE_URL = "https://github.com/JuneYaooo/capsule-cinema"
CAPSULE_COMMIT = "5cae00e854a6b7940a6f0a172c7e5232dc9285ae"
VIDEOMD_VERSION = "1.2.0"
UPSTREAM_PINS = {
    "rea-video": f"{REA_URL}@{REA_COMMIT}",
    "capsule-cinema": f"{CAPSULE_URL}@{CAPSULE_COMMIT}",
    "videomd": f"PyPI:videomd=={VIDEOMD_VERSION} (Apache-2.0)",
}

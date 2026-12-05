"""Tests für die zentrale Speicherverwaltung."""

from __future__ import annotations

import json
import os
from collections import namedtuple

import pytest
from storage.manager import (
    GIB,
    MANAGED_CACHE_DIR,
    MANAGED_MARKER,
    MIB,
    StorageError,
    StorageManager,
)

Disk = namedtuple("Disk", "total used free")


def _manager(tmp_path, free=10 * GIB, *, clock=None):
    return StorageManager(
        root=tmp_path,
        disk_usage=lambda _path: Disk(100 * GIB, 100 * GIB - free, free),
        **({"clock": clock} if clock else {}),
    )


def test_default_paths_stay_below_the_configured_root(tmp_path):
    manager = _manager(tmp_path)

    assert manager.path("assets") == tmp_path / "media"
    assert manager.path("renders") == tmp_path / "renders"
    assert manager.path("previews") == tmp_path / MANAGED_CACHE_DIR / "previews"
    assert manager.config.min_free_bytes == 256 * MIB


def test_config_is_persisted_and_reloaded(tmp_path):
    manager = _manager(tmp_path)
    result = manager.update(min_free_bytes=1 * GIB, temp_max_age_hours=6)

    assert result["restart_required"] is False
    assert manager.config_path.is_file()
    reloaded = StorageManager(config_path=manager.config_path)
    assert reloaded.config.min_free_bytes == 1 * GIB
    assert reloaded.config.temp_max_age_hours == 6


def test_root_must_be_a_directory(tmp_path):
    file_path = tmp_path / "not-a-directory.txt"
    file_path.write_text("x", encoding="utf-8")
    manager = _manager(tmp_path)

    with pytest.raises(StorageError, match="Verzeichnis"):
        manager.update(root=str(file_path))


def test_legacy_default_cache_paths_migrate_to_the_managed_subtree(tmp_path):
    config = tmp_path / "storage.json"
    config.write_text(
        json.dumps(
            {
                "root": str(tmp_path),
                "paths": {"temp": "temp", "previews": "cache/previews"},
            }
        ),
        encoding="utf-8",
    )

    manager = StorageManager(config_path=config)

    assert manager.path("temp") == tmp_path / MANAGED_CACHE_DIR / "temp"
    assert manager.path("previews") == tmp_path / MANAGED_CACHE_DIR / "previews"


def test_relative_path_escape_is_rejected(tmp_path):
    manager = _manager(tmp_path)

    with pytest.raises(StorageError, match="verlässt"):
        manager.update(paths={"assets": "../outside"})


def test_absolute_external_path_is_allowed(tmp_path):
    manager = _manager(tmp_path)
    external = tmp_path.parent / "external-ssd"
    result = manager.update(paths={"renders": str(external)})

    assert result["restart_required"] is True
    assert manager.path("renders") == external.resolve()


def test_preflight_reports_shortfall_after_reserve(tmp_path):
    manager = _manager(tmp_path, free=100 * MIB)

    blocked = manager.preflight(60 * MIB, reserve_bytes=50 * MIB)
    allowed = manager.preflight(40 * MIB, reserve_bytes=50 * MIB)

    assert blocked["ok"] is False
    assert blocked["shortfall_bytes"] == 10 * MIB
    assert blocked["suggestion"]
    assert allowed["ok"] is True
    assert allowed["shortfall_bytes"] == 0


def test_preflight_measures_the_category_drive_not_only_the_root(tmp_path):
    external = tmp_path / "external-ssd"
    external.mkdir()

    def usage(path):
        if "external-ssd" in str(path):
            return Disk(100 * GIB, 100 * GIB - 10 * MIB, 10 * MIB)
        return Disk(100 * GIB, 100 * GIB - 10 * GIB, 10 * GIB)

    manager = StorageManager(
        root=tmp_path,
        paths={"renders": str(external)},
        disk_usage=usage,
    )

    assert manager.preflight(1 * GIB)["ok"] is True
    blocked = manager.preflight(1 * GIB, category="renders")
    assert blocked["ok"] is False
    assert blocked["category"] == "renders"
    assert blocked["target"] == str(external)
    assert blocked["free_bytes"] == 10 * MIB


def test_render_estimate_scales_with_pixels_and_duration():
    small = StorageManager.estimate_render_bytes(
        width=1280, height=720, fps=30, duration_s=10
    )
    large = StorageManager.estimate_render_bytes(
        width=3840, height=2160, fps=30, duration_s=10
    )
    longer = StorageManager.estimate_render_bytes(
        width=3840, height=2160, fps=30, duration_s=20
    )

    assert 64 * MIB <= small <= large < longer


def test_cleanup_only_touches_cleanable_categories(tmp_path):
    manager = _manager(tmp_path)
    manager.ensure(("assets", "previews", "temp"))
    asset = manager.path("assets") / "keep.mp4"
    preview = manager.path("previews") / "old_preview.mp4"
    old_temp = manager.path("temp") / "old.tmp"
    new_temp = manager.path("temp") / "new.tmp"
    for path in (asset, preview, old_temp, new_temp):
        path.write_bytes(b"x" * 1024)
    old = 0
    os.utime(preview, (old, old))
    os.utime(old_temp, (old, old))

    result = manager.cleanup(["previews", "temp"])

    assert asset.exists()
    assert not preview.exists()
    assert not old_temp.exists()
    assert new_temp.exists()
    assert result["files"] == 2
    assert result["freed_bytes"] == 2048


def test_cleanup_refuses_an_unmanaged_external_directory(tmp_path):
    personal = tmp_path.parent / f"{tmp_path.name}-personal"
    personal.mkdir()
    keep = personal / "keep-me.txt"
    keep.write_text("private", encoding="utf-8")
    manager = _manager(tmp_path)
    manager.update(paths={"temp": str(personal)})

    with pytest.raises(StorageError, match="nicht als Studio-Cache markiert"):
        manager.cleanup(["temp"], max_age_hours=0)

    assert keep.exists()
    assert not (personal / MANAGED_MARKER).exists()


def test_cleanup_claims_a_new_empty_external_cache(tmp_path):
    external = tmp_path.parent / f"{tmp_path.name}-external-cache"
    external.mkdir()
    manager = _manager(tmp_path)
    manager.update(paths={"temp": str(external)})
    old = external / "old.tmp"
    old.write_bytes(b"old")

    assert (external / MANAGED_MARKER).is_file()
    result = manager.cleanup(["temp"], max_age_hours=0)

    assert result["files"] == 1
    assert not old.exists()
    assert (external / MANAGED_MARKER).exists()


def test_cleanup_rejects_overlapping_category_paths(tmp_path):
    manager = _manager(tmp_path)
    external = tmp_path.parent / f"{tmp_path.name}-overlap"
    external.mkdir()
    manager.update(
        paths={"previews": str(external), "proxies": str(external / "proxies")}
    )
    keep = manager.path("proxies") / "keep.mp4"
    keep.write_bytes(b"keep")

    with pytest.raises(StorageError, match="überlappt"):
        manager.cleanup(["previews"], max_age_hours=0)

    assert keep.exists()


def test_marked_external_cache_cannot_become_deletable_via_root_change(tmp_path):
    outside = tmp_path.parent / f"{tmp_path.name}-marked"
    outside.mkdir()
    manager = StorageManager(root=tmp_path)
    manager.update(paths={"temp": str(outside)})
    keep = outside / "keep.txt"
    keep.write_text("private", encoding="utf-8")

    with pytest.raises(StorageError, match="Root-Wechsel"):
        manager.update(root=outside.parent)

    assert keep.exists()
    assert manager.root == tmp_path


def test_personal_root_cache_paths_are_not_deletable(tmp_path):
    personal = tmp_path.parent / f"{tmp_path.name}-personal-root"
    (personal / "temp").mkdir(parents=True)
    keep = personal / "temp" / "keep-me.txt"
    keep.write_text("private", encoding="utf-8")
    manager = StorageManager(root=personal)

    result = manager.cleanup(["temp"], max_age_hours=0)

    assert result["files"] == 0
    assert keep.exists()
    with pytest.raises(StorageError, match=r"\.faceless-studio/cache"):
        manager.update(paths={"temp": str(personal / "temp")})


def test_unreachable_drive_is_a_warning_not_a_500(tmp_path):
    def unavailable(_path):
        raise OSError("drive offline")

    manager = StorageManager(root=tmp_path, disk_usage=unavailable)
    summary = manager.summary()
    report = manager.preflight(1 * MIB)

    assert summary["disk"]["free_human"] == "nicht verfügbar"
    assert any(item["code"] == "disk_unavailable" for item in summary["warnings"])
    assert report["ok"] is False
    assert report["error"] == "drive offline"


def test_cleanup_rejects_unlisted_categories(tmp_path):
    manager = _manager(tmp_path)

    with pytest.raises(StorageError, match="Nicht bereinigbare"):
        manager.cleanup(["assets"])


def test_summary_reports_real_disk_and_warnings(tmp_path):
    manager = _manager(tmp_path, free=100 * MIB)

    summary = manager.summary()

    assert summary["disk"]["free_bytes"] == 100 * MIB
    assert summary["disk"]["used_percent"] == 99.9
    assert any(item["code"] == "free_below_reserve" for item in summary["warnings"])
    assert summary["cleanable_categories"] == ["previews", "proxies", "temp"]

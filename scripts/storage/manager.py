"""Zentrale, sichere Speicherverwaltung für Projekte, Assets und Renders.

Die Verwaltung kennt ausschließlich konfigurierte Kategorien. Löschoperationen
sind auf Preview-/Proxy-/Temp-Caches begrenzt und prüfen vor jedem ``unlink``,
dass die Datei tatsächlich innerhalb des konfigurierten Kategoriepfads liegt.
Es werden niemals Assets, Renders, Exporte, Modelle oder Trainingsdaten
automatisch gelöscht.
"""

from __future__ import annotations

import json
import os
import shutil
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app_paths import data_root

GIB = 1024**3
MIB = 1024**2

DEFAULT_MIN_FREE_BYTES = 256 * MIB
DEFAULT_CACHE_LIMIT_BYTES = 10 * GIB
DEFAULT_TEMP_MAX_AGE_HOURS = 24

#: Relativer Standardpfad je Kategorie. Alle Pfade bleiben unter dem Root,
#: sofern der Nutzer nicht ausdrücklich einen absoluten externen Pfad setzt.
#: Nur dieser app-eigene Unterbaum des Roots ist automatisch löschbar.
#: Ein frei gewählter Root (z. B. Dokumente) macht seine übrigen Dateien
#: dadurch nicht zu Studio-Caches.
MANAGED_CACHE_DIR = ".faceless-studio/cache"

CATEGORY_DEFAULTS: dict[str, str] = {
    "assets": "media",
    "models": "models",
    "renders": "renders",
    "previews": f"{MANAGED_CACHE_DIR}/previews",
    "proxies": f"{MANAGED_CACHE_DIR}/proxies",
    "temp": f"{MANAGED_CACHE_DIR}/temp",
    "training": "training",
    "builds": "build",
    "exports": "exports",
    "evidence": "evidence",
}

#: Nur diese Kategorien dürfen durch die automatische Bereinigung entfernt
#: werden. ``assets``, ``renders``, ``exports``, ``models`` und ``training``
#: sind ausdrücklich nicht enthalten.
CLEANABLE_CATEGORIES: tuple[str, ...] = ("previews", "proxies", "temp")

#: Marker, der ein externes Verzeichnis als Studio-eigenen Cache ausweist.
#: Ohne Marker wird außerhalb des Storage-Roots nichts automatisch gelöscht.
MANAGED_MARKER = ".faceless-studio-cache"
MARKER_APP = "faceless-studio"


class StorageError(ValueError):
    """Ungültige Speicherkonfiguration oder unsicherer Pfad."""


class StorageInsufficient(RuntimeError):
    """Ein Job wurde wegen zu wenig freiem Speicher nicht gestartet."""

    def __init__(self, message: str, report: dict[str, Any]) -> None:
        super().__init__(message)
        self.report = report


@dataclass
class StorageConfig:
    root: str
    paths: dict[str, str] = field(default_factory=dict)
    min_free_bytes: int = DEFAULT_MIN_FREE_BYTES
    cache_limit_bytes: int = DEFAULT_CACHE_LIMIT_BYTES
    temp_max_age_hours: int = DEFAULT_TEMP_MAX_AGE_HOURS

    def to_dict(self) -> dict[str, Any]:
        return {
            "root": self.root,
            "paths": dict(self.paths),
            "min_free_bytes": int(self.min_free_bytes),
            "cache_limit_bytes": int(self.cache_limit_bytes),
            "temp_max_age_hours": int(self.temp_max_age_hours),
        }

    @classmethod
    def from_dict(cls, payload: Any, *, fallback_root: str) -> StorageConfig:
        if not isinstance(payload, dict):
            return cls(root=fallback_root)

        root = str(payload.get("root") or fallback_root).strip()
        if not root:
            root = fallback_root

        raw_paths = payload.get("paths")
        paths: dict[str, str] = {}
        if isinstance(raw_paths, dict):
            for key, value in raw_paths.items():
                if key in CATEGORY_DEFAULTS and isinstance(value, str) and value.strip():
                    paths[str(key)] = value.strip()

        def _positive_int(key: str, default: int, minimum: int = 0) -> int:
            try:
                value = int(payload.get(key, default))
            except (TypeError, ValueError):
                return default
            return max(minimum, value)

        return cls(
            root=root,
            paths=paths,
            min_free_bytes=_positive_int("min_free_bytes", DEFAULT_MIN_FREE_BYTES),
            cache_limit_bytes=_positive_int("cache_limit_bytes", DEFAULT_CACHE_LIMIT_BYTES),
            temp_max_age_hours=_positive_int(
                "temp_max_age_hours", DEFAULT_TEMP_MAX_AGE_HOURS, minimum=1
            ),
        )


def _resolved(path: Path) -> Path:
    try:
        return path.resolve(strict=False)
    except OSError:
        return path.absolute()


def _is_within(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


def _tree_usage(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"bytes": 0, "files": 0, "exists": False}
    if path.is_symlink():
        return {"bytes": 0, "files": 0, "exists": True}
    total = 0
    files = 0
    for dirpath, dirnames, filenames in os.walk(path, followlinks=False):
        directory = Path(dirpath)
        dirnames[:] = [
            name for name in dirnames if not (directory / name).is_symlink()
        ]
        for name in filenames:
            if name == MANAGED_MARKER:
                continue
            candidate = directory / name
            if candidate.is_symlink():
                continue
            try:
                total += candidate.stat().st_size
                files += 1
            except OSError:
                continue
    return {"bytes": total, "files": files, "exists": True}


def _format_bytes(value: int) -> str:
    size = float(max(0, int(value)))
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if size < 1024 or unit == "TiB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TiB"


class StorageManager:
    """Persistente Speicherkonfiguration mit echten Laufwerksmessungen."""

    def __init__(
        self,
        root: Path | str | None = None,
        *,
        config_path: Path | str | None = None,
        paths: dict[str, str] | None = None,
        disk_usage: Callable[[Path], Any] = shutil.disk_usage,
        clock: Callable[[], float] = time.time,
    ) -> None:
        configured_root = Path(root).expanduser() if root else data_root()
        self._config_path = (
            Path(config_path).expanduser()
            if config_path
            else configured_root / "storage.json"
        )
        payload: Any = {}
        if self._config_path.is_file():
            try:
                payload = json.loads(self._config_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                payload = {}

        config = StorageConfig.from_dict(payload, fallback_root=str(configured_root))
        # Migration: frühere Defaults lagen direkt im Root; die neuen Defaults
        # liegen im app-eigenen Cache-Unterbaum.
        legacy_defaults = {
            "previews": "cache/previews",
            "proxies": "cache/proxies",
            "temp": "temp",
        }
        for category, old_value in legacy_defaults.items():
            if config.paths.get(category) == old_value:
                config.paths.pop(category, None)
        selected_root = Path(config.root).expanduser()
        if root is not None:
            selected_root = configured_root
        if not selected_root.is_absolute():
            raise StorageError("Der Storage-Root muss ein absoluter Pfad sein.")
        self._root = _resolved(selected_root)
        if self._root.exists() and not self._root.is_dir():
            raise StorageError("Der Storage-Root muss ein Verzeichnis sein.")
        self._config = config
        self._config.root = str(self._root)
        if paths:
            for key, value in paths.items():
                self._validate_category_path(key, value, root=self._root)
                self._config.paths[key] = value
        self._disk_usage = disk_usage
        self._clock = clock
        self._config_path.parent.mkdir(parents=True, exist_ok=True)

    # -- Konfiguration ----------------------------------------------------

    @property
    def config_path(self) -> Path:
        return self._config_path

    @property
    def root(self) -> Path:
        return self._root

    @property
    def config(self) -> StorageConfig:
        return self._config

    def _validate_category_path(self, category: str, value: str, *, root: Path) -> Path:
        if category not in CATEGORY_DEFAULTS:
            raise StorageError(f"Unbekannte Storage-Kategorie: {category}")
        raw = (value or "").strip()
        if not raw:
            raise StorageError(f"Pfad für {category} darf nicht leer sein.")
        candidate = Path(raw).expanduser()
        if candidate.is_absolute():
            resolved = _resolved(candidate)
        else:
            resolved = _resolved(root / candidate)
            if not _is_within(resolved, _resolved(root)):
                raise StorageError(
                    f"Relativer Pfad für {category} verlässt den Storage-Root."
                )
        if resolved == _resolved(root):
            raise StorageError(
                f"Der Storage-Root darf nicht selbst als {category}-Pfad verwendet werden."
            )
        return resolved

    def path(self, category: str) -> Path:
        if category not in CATEGORY_DEFAULTS:
            raise StorageError(f"Unbekannte Storage-Kategorie: {category}")
        raw = self._config.paths.get(category) or CATEGORY_DEFAULTS[category]
        return self._validate_category_path(category, raw, root=self._root)

    def paths(self) -> dict[str, str]:
        return {category: str(self.path(category)) for category in CATEGORY_DEFAULTS}

    def _is_managed(self, category: str, target: Path) -> bool:
        """Nur der dedizierte Cache-Unterbaum oder ein markierter Externer ist löschbar.

        Liegt ein Ziel unter dem Root, gilt der Marker nicht: Nach einem
        Root-Wechsel auf ein Elternverzeichnis darf ein früher externer Cache
        keine privaten Dateien unter dem neuen Root freigeben.
        """
        resolved = _resolved(target)
        cache_root = _resolved(self._root / MANAGED_CACHE_DIR)
        if _is_within(resolved, cache_root):
            return True
        if _is_within(resolved, _resolved(self._root)):
            return False
        marker = target / MANAGED_MARKER
        try:
            payload = json.loads(marker.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False
        return (
            isinstance(payload, dict)
            and payload.get("app") == MARKER_APP
            and payload.get("category") == category
        )

    def _claim_managed(self, category: str, target: Path) -> None:
        """Markiere ein leeres externes Ziel als Studio-Cache.

        Ein nicht leeres Verzeichnis wird bewusst nicht übernommen: der Nutzer
        könnte dort private Dateien abgelegt haben. Cleanup verweigert solche
        Ziele, bis sie leer sind oder explizit als Cache markiert wurden.
        """
        if category not in CLEANABLE_CATEGORIES:
            return
        resolved = _resolved(target)
        if resolved.parent == resolved:
            raise StorageError(
                f"Die Laufwerkswurzel darf nicht als {category}-Cache dienen: {target}"
            )
        if _is_within(resolved, self._root):
            return
        try:
            if target.exists():
                if not target.is_dir():
                    raise StorageError(f"Cache-Pfad ist kein Verzeichnis: {target}")
                if any(target.iterdir()):
                    return
            target.mkdir(parents=True, exist_ok=True)
            marker = target / MANAGED_MARKER
            marker.write_text(
                json.dumps(
                    {"app": MARKER_APP, "category": category}, ensure_ascii=False
                )
                + "\n",
                encoding="utf-8",
            )
        except OSError as exc:
            raise StorageError(
                f"Externer Cache-Pfad ist nicht erreichbar: {target} ({exc})"
            ) from exc

    def _assert_cleanable_target(self, category: str, target: Path) -> None:
        """Verhindere Laufwerkswurzeln, Root-Eltern und Kategorie-Überlappung."""
        if target.parent == target:
            raise StorageError(
                f"Die Laufwerkswurzel darf nicht als {category}-Cache dienen: {target}"
            )
        root = _resolved(self._root)
        resolved = _resolved(target)
        if _is_within(root, resolved):
            raise StorageError(
                f"Der {category}-Pfad darf nicht oberhalb des Storage-Roots liegen: {target}"
            )
        for other in CATEGORY_DEFAULTS:
            if other == category:
                continue
            other_path = _resolved(self.path(other))
            if _is_within(resolved, other_path) or _is_within(other_path, resolved):
                raise StorageError(
                    f"Der {category}-Pfad überlappt die Kategorie {other}: {target}"
                )

    def ensure(self, categories: Iterable[str] | None = None) -> dict[str, str]:
        created: dict[str, str] = {}
        for category in categories or ("assets", "renders"):
            target = self.path(category)
            try:
                target.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                raise StorageError(
                    f"Speicherpfad für {category} ist nicht erreichbar: {target} ({exc})"
                ) from exc
            self._claim_managed(category, target)
            created[category] = str(target)
        return created

    def update(
        self,
        *,
        root: str | Path | None = None,
        paths: dict[str, str] | None = None,
        min_free_bytes: int | None = None,
        cache_limit_bytes: int | None = None,
        temp_max_age_hours: int | None = None,
    ) -> dict[str, Any]:
        old_root = self._root
        old_paths = dict(self._config.paths)
        new_root = old_root
        if root is not None:
            candidate = Path(root).expanduser()
            if not candidate.is_absolute():
                raise StorageError("Der Storage-Root muss ein absoluter Pfad sein.")
            new_root = _resolved(candidate)
            if new_root.exists() and not new_root.is_dir():
                raise StorageError("Der Storage-Root muss ein Verzeichnis sein.")

        new_paths = dict(self._config.paths)
        if paths is not None:
            for category, value in paths.items():
                target = self._validate_category_path(category, str(value), root=new_root)
                if (
                    category in CLEANABLE_CATEGORIES
                    and _is_within(_resolved(target), _resolved(new_root))
                    and not _is_within(
                        _resolved(target), _resolved(new_root / MANAGED_CACHE_DIR)
                    )
                ):
                    raise StorageError(
                        f"{category} muss innerhalb von "
                        f"{MANAGED_CACHE_DIR} unter dem Storage-Root liegen, "
                        "damit keine privaten Root-Dateien gelöscht werden."
                    )
                new_paths[category] = str(value).strip()
                self._claim_managed(category, target)

        if new_root != old_root:
            # Auch bestehende Cleanable-Pfade müssen zum neuen Root passen;
            # sonst könnte ein früher markierter Cache unter dem neuen Root
            # private Dateien freigeben.
            for category in CLEANABLE_CATEGORIES:
                raw = new_paths.get(category) or CATEGORY_DEFAULTS[category]
                target = self._validate_category_path(category, raw, root=new_root)
                if _is_within(
                    target, new_root
                ) and not _is_within(target, new_root / MANAGED_CACHE_DIR):
                    raise StorageError(
                        f"{category} liegt nach dem Root-Wechsel unter dem neuen "
                        f"Root, aber außerhalb von {MANAGED_CACHE_DIR}; "
                        "der Root-Wechsel wird verweigert."
                    )

        if min_free_bytes is not None:
            if int(min_free_bytes) < 0:
                raise StorageError("Die Mindestreserve darf nicht negativ sein.")
            self._config.min_free_bytes = int(min_free_bytes)
        if cache_limit_bytes is not None:
            if int(cache_limit_bytes) <= 0:
                raise StorageError("Das Cache-Limit muss positiv sein.")
            self._config.cache_limit_bytes = int(cache_limit_bytes)
        if temp_max_age_hours is not None:
            if int(temp_max_age_hours) < 1:
                raise StorageError("Das Temp-Alter muss mindestens 1 Stunde betragen.")
            self._config.temp_max_age_hours = int(temp_max_age_hours)

        self._root = new_root
        self._config.root = str(new_root)
        self._config.paths = new_paths
        self._save()
        return {
            "restart_required": new_root != old_root or new_paths != old_paths,
            "storage": self.summary(),
        }

    def _save(self) -> None:
        self._config_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self._config_path.with_suffix(self._config_path.suffix + ".tmp")
        temporary.write_text(
            json.dumps(self._config.to_dict(), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        temporary.replace(self._config_path)

    # -- Messungen --------------------------------------------------------

    def _existing_probe(self, path: Path | None = None) -> Path:
        candidate = path or self._root
        while not candidate.exists() and candidate != candidate.parent:
            candidate = candidate.parent
        return candidate

    def disk(self, path: Path | str | None = None) -> dict[str, Any]:
        """Freien Speicher des Laufwerks messen, auf dem ``path`` liegt.

        Kategorien dürfen auf externen Laufwerken liegen; deshalb wird nicht
        pauschal der Root-Datenträger gemessen. Nicht existierende Pfade werden
        über ihren nächsten existierenden Elternpfad aufgelöst.
        """
        probe = Path(path).expanduser() if path is not None else self._root
        try:
            usage = self._disk_usage(self._existing_probe(_resolved(probe)))
        except OSError as exc:
            return {
                "total_bytes": 0,
                "used_bytes": 0,
                "free_bytes": 0,
                "used_percent": 0.0,
                "free_human": "nicht verfügbar",
                "total_human": "nicht verfügbar",
                "error": str(exc),
            }
        total = int(getattr(usage, "total", 0))
        used = int(getattr(usage, "used", 0))
        free = int(getattr(usage, "free", 0))
        percent = round((used / total) * 100, 1) if total else 0.0
        return {
            "total_bytes": total,
            "used_bytes": used,
            "free_bytes": free,
            "used_percent": percent,
            "free_human": _format_bytes(free),
            "total_human": _format_bytes(total),
        }

    def category_usage(self) -> dict[str, dict[str, Any]]:
        result: dict[str, dict[str, Any]] = {}
        for category in CATEGORY_DEFAULTS:
            try:
                target = self.path(category)
            except StorageError as exc:
                result[category] = {
                    "bytes": 0,
                    "files": 0,
                    "exists": False,
                    "path": None,
                    "error": str(exc),
                }
                continue
            usage = _tree_usage(target)
            result[category] = {**usage, "path": str(target)}
        return result

    def _warnings(
        self, disk: dict[str, Any], categories: dict[str, dict[str, Any]] | None
    ) -> list[dict[str, str]]:
        warnings: list[dict[str, str]] = []
        free = int(disk["free_bytes"])
        total = int(disk["total_bytes"])
        if disk.get("error"):
            warnings.append(
                {
                    "code": "disk_unavailable",
                    "severity": "error",
                    "message": "Laufwerk nicht erreichbar: " + str(disk["error"]),
                }
            )
        elif free < self._config.min_free_bytes:
            warnings.append(
                {
                    "code": "free_below_reserve",
                    "severity": "error",
                    "message": (
                        f"Nur {_format_bytes(free)} frei; die Reserve von "
                        f"{_format_bytes(self._config.min_free_bytes)} ist unterschritten."
                    ),
                }
            )
        if not disk.get("error") and total and free / total < 0.05:
            warnings.append(
                {
                    "code": "disk_critical",
                    "severity": "warning",
                    "message": "Weniger als 5 % des Laufwerks sind frei.",
                }
            )
        if categories:
            cache_bytes = sum(
                int(categories[name]["bytes"]) for name in ("previews", "proxies")
            )
            if cache_bytes > self._config.cache_limit_bytes:
                warnings.append(
                    {
                        "code": "cache_over_limit",
                        "severity": "warning",
                        "message": (
                            f"Preview-/Proxy-Cache belegt {_format_bytes(cache_bytes)} "
                            f"und überschreitet das Limit von "
                            f"{_format_bytes(self._config.cache_limit_bytes)}."
                        ),
                    }
                )
            missing = [
                name
                for name in CATEGORY_DEFAULTS
                if not categories[name].get("exists", False)
            ]
            if missing:
                warnings.append(
                    {
                        "code": "paths_missing",
                        "severity": "info",
                        "message": "Noch nicht angelegte Pfade: " + ", ".join(missing),
                    }
                )
            unmanaged = [
                name
                for name in CLEANABLE_CATEGORIES
                if categories[name].get("exists", False)
                and not self._is_managed(name, self.path(name))
            ]
            if unmanaged:
                warnings.append(
                    {
                        "code": "cache_unmanaged",
                        "severity": "error",
                        "message": "Nicht als Studio-Cache markiert (Cleanup gesperrt): "
                        + ", ".join(unmanaged),
                    }
                )
        return warnings

    def summary(self, *, include_categories: bool = True) -> dict[str, Any]:
        disk = self.disk()
        categories = self.category_usage() if include_categories else None
        return {
            "config": self._config.to_dict(),
            "root": str(self._root),
            "paths": self.paths(),
            "disk": disk,
            "categories": categories,
            "warnings": self._warnings(disk, categories),
            "cleanable_categories": list(CLEANABLE_CATEGORIES),
            "units": {"gib": GIB, "mib": MIB},
        }

    def preflight(
        self,
        required_bytes: int,
        *,
        reserve_bytes: int | None = None,
        category: str | None = None,
    ) -> dict[str, Any]:
        required = max(0, int(required_bytes))
        reserve = (
            int(reserve_bytes)
            if reserve_bytes is not None
            else int(self._config.min_free_bytes)
        )
        reserve = max(0, reserve)
        target = self.path(category) if category else self._root
        disk = self.disk(target)
        if disk.get("error"):
            return {
                "ok": False,
                "required_bytes": required,
                "reserve_bytes": reserve,
                "free_bytes": 0,
                "available_bytes": 0,
                "shortfall_bytes": required,
                "category": category,
                "target": str(target),
                "error": disk["error"],
                "message": "Speicherziel nicht erreichbar: " + str(disk["error"]),
                "suggestion": "Laufwerk verbinden oder unter Settings → Storage "
                "einen erreichbaren Zielpfad wählen.",
            }
        free = int(disk["free_bytes"])
        available = max(0, free - reserve)
        shortfall = max(0, required - available)
        ok = shortfall == 0
        message = "Genügend Speicher für den Job."
        if not ok:
            message = (
                f"Zu wenig Speicher: {_format_bytes(required)} benötigt, "
                f"{_format_bytes(available)} nach Reserve verfügbar."
            )
        return {
            "ok": ok,
            "required_bytes": required,
            "reserve_bytes": reserve,
            "free_bytes": free,
            "available_bytes": available,
            "shortfall_bytes": shortfall,
            "category": category,
            "target": str(target),
            "message": message,
            "suggestion": None
            if ok
            else (
                "Cache bereinigen oder unter Settings → Storage einen anderen "
                "Zielpfad auf einem Laufwerk mit mehr freiem Speicher wählen."
            ),
        }

    @staticmethod
    def estimate_render_bytes(
        *, width: int, height: int, fps: int, duration_s: float
    ) -> int:
        """Konservative, transparente Schätzung für einen H.264-Render.

        Die Schätzung ist kein Versprechen der finalen Dateigröße. Sie skaliert
        die Bitrate mit Pixelzahl und Bildrate und enthält 15 % Overhead sowie
        eine Mindestreserve für Container/Filtergraph.
        """
        duration = max(0.0, float(duration_s))
        pixels = max(1, int(width)) * max(1, int(height))
        reference = 1920 * 1080 * 30
        scale = (pixels * max(1, int(fps))) / reference
        video_bps = max(2_000_000.0, min(80_000_000.0, 10_000_000.0 * scale))
        audio_bps = 192_000.0
        estimate = ((video_bps + audio_bps) / 8.0) * duration * 1.15
        return max(64 * MIB, int(estimate))

    # -- Sichere Bereinigung ---------------------------------------------

    def cleanup(
        self,
        categories: Iterable[str] | None = None,
        *,
        max_age_hours: float | None = None,
    ) -> dict[str, Any]:
        requested = list(categories or CLEANABLE_CATEGORIES)
        invalid = [name for name in requested if name not in CLEANABLE_CATEGORIES]
        if invalid:
            raise StorageError(
                "Nicht bereinigbare Kategorien: "
                + ", ".join(invalid)
                + f". Erlaubt: {', '.join(CLEANABLE_CATEGORIES)}."
            )
        if not requested:
            raise StorageError("Mindestens eine Kategorie muss angegeben werden.")

        targets: dict[str, Path] = {}
        for category in requested:
            target = self.path(category)
            if target.exists():
                self._assert_cleanable_target(category, target)
                if not self._is_managed(category, target):
                    raise StorageError(
                        f"{category} ist nicht als Studio-Cache markiert und wird "
                        "nicht automatisch gelöscht. Leeres externes Verzeichnis "
                        "zuerst über die Storage-Konfiguration übernehmen."
                    )
            targets[category] = target

        now = self._clock()
        result: dict[str, Any] = {
            "categories": {},
            "freed_bytes": 0,
            "files": 0,
            "errors": [],
        }
        for category in requested:
            target = targets[category]
            threshold_hours = (
                float(max_age_hours)
                if max_age_hours is not None
                else float(self._config.temp_max_age_hours)
                if category == "temp"
                else 0.0
            )
            threshold_seconds = max(0.0, threshold_hours * 3600)
            category_result = {"freed_bytes": 0, "files": 0, "path": str(target)}
            if not target.exists():
                result["categories"][category] = category_result
                continue
            for dirpath, dirnames, filenames in os.walk(target, followlinks=False):
                directory = Path(dirpath)
                dirnames[:] = [
                    name
                    for name in dirnames
                    if not (directory / name).is_symlink()
                ]
                for name in filenames:
                    if name == MANAGED_MARKER:
                        continue
                    candidate = directory / name
                    if candidate.is_symlink():
                        continue
                    resolved = _resolved(candidate)
                    if not _is_within(resolved, _resolved(target)):
                        result["errors"].append(
                            f"Übersprungen (außerhalb des Kategoriepfads): {candidate}"
                        )
                        continue
                    try:
                        stat = candidate.stat()
                    except OSError as exc:
                        result["errors"].append(f"{candidate}: {exc}")
                        continue
                    if now - stat.st_mtime < threshold_seconds:
                        continue
                    try:
                        size = stat.st_size
                        candidate.unlink()
                    except OSError as exc:
                        result["errors"].append(f"{candidate}: {exc}")
                        continue
                    category_result["freed_bytes"] += size
                    category_result["files"] += 1
            result["categories"][category] = category_result
            result["freed_bytes"] += category_result["freed_bytes"]
            result["files"] += category_result["files"]

        result["message"] = (
            f"{result['files']} Datei(en) entfernt, "
            f"{_format_bytes(result['freed_bytes'])} freigegeben."
        )
        result["storage"] = self.summary()
        return result

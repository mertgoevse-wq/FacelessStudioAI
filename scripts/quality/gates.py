"""Quality Gates Engine für Faceless Studio AI (Milestone 2 / M2A.5).
Validiert Video-, Audio- und Metrik-Qualitätsstandards (CLIP, VMAF, EBU R128 Loudness, True Peak, Sync, Technical).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class QualityReport:
    passed: bool
    failures: list[str] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)


class QualityGateEngine:
    """Prüft Qualitätsmetriken gegen definierte Schwellenwerte."""

    def __init__(
        self,
        min_clip_score: float = 0.85,
        min_vmaf: float = 95.0,
        target_loudness_lufs: float = -14.0,
        loudness_tolerance: float = 0.5,
        max_true_peak_db: float = -1.0,
        max_sync_offset_ms: float = 40.0,
    ) -> None:
        self.min_clip_score = min_clip_score
        self.min_vmaf = min_vmaf
        self.target_loudness_lufs = target_loudness_lufs
        self.loudness_tolerance = loudness_tolerance
        self.max_true_peak_db = max_true_peak_db
        self.max_sync_offset_ms = max_sync_offset_ms

    def evaluate(self, metrics: dict[str, Any]) -> QualityReport:
        failures: list[str] = []

        # 1. CLIP Score
        clip_score = metrics.get("clip_score", 0.0)
        if clip_score < self.min_clip_score:
            failures.append(f"CLIP Score {clip_score} liegt unter Minimum {self.min_clip_score}")

        # 2. VMAF Score
        vmaf_score = metrics.get("vmf_score", 0.0)
        if vmaf_score < self.min_vmaf:
            failures.append(f"VMAF Score {vmaf_score} liegt unter Minimum {self.min_vmaf}")

        # 3. Loudness (EBU R128)
        loudness = metrics.get("loudness_lufs", -99.0)
        if abs(loudness - self.target_loudness_lufs) > self.loudness_tolerance:
            failures.append(
                f"Loudness {loudness} LUFS weicht zu stark vom Ziel {self.target_loudness_lufs} LUFS ab (Toleranz: ±{self.loudness_tolerance})"
            )

        # 4. True Peak
        true_peak = metrics.get("true_peak_db", 0.0)
        if true_peak > self.max_true_peak_db:
            failures.append(f"True Peak {true_peak} dBTP überschreitet Maximum {self.max_true_peak_db} dBTP")

        # 5. A/V Sync Offset
        sync_offset = metrics.get("sync_offset_ms", 999.0)
        if sync_offset > self.max_sync_offset_ms:
            failures.append(f"A/V Sync Offset {sync_offset} ms überschreitet Maximum {self.max_sync_offset_ms} ms")

        # 6. Captions
        has_captions = metrics.get("has_captions", False)
        if not has_captions:
            failures.append("Keine Wort-für-Wort Untertitel (Captions) vorhanden")

        # 7. Resolution & FPS
        resolution = metrics.get("resolution", (0, 0))
        if resolution != (1080, 1920):
            failures.append(f"Auflösung {resolution} entspricht nicht dem Standard (1080, 1920)")

        fps = metrics.get("fps", 0.0)
        if fps < 30.0:
            failures.append(f"Framerate {fps} FPS liegt unter Minimum 30 FPS")

        return QualityReport(
            passed=len(failures) == 0,
            failures=failures,
            metrics=metrics,
        )

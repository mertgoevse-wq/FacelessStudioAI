"""Verifikationsskript für den vollständigen Faceless Studio AI Produktions-Workflow."""

from __future__ import annotations

import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from scripts.autonomous_runtime import AutonomousProductionRuntime
from scripts.integrations.rea_video_analyzer import ReaVideoAnalyzer
from scripts.quality_gates import QualityGates
from scripts.state.project import ProductionProjectState
from scripts.timeline.engine import MultitrackTimelineEngine


def verify_all():
    print("=== Starte Faceless Studio AI Runtime-Verifikation ===")

    # 1. Autonomous Production Runtime
    print("[1] Teste AutonomousProductionRuntime...")
    runtime = AutonomousProductionRuntime(db_path=":memory:")
    project_id = runtime.start_session("Dokumentarfilm: Die Verlangsamung der Erde", duration=120)
    print(f"    -> Projekt erstellt mit ID: {project_id}")

    status = runtime.get_session_status(project_id)
    print(f"    -> Session Status: {status}")
    assert status["ready_tasks_count"] > 0

    result = runtime.run_demo_production(duration=120)
    print(f"    -> Produktionsergebnis: {result['status']} — {result['message']}")
    assert result["status"] == "completed"

    # 2. Project State & OCC
    print("[2] Teste ProductionProjectState & OCC...")
    state = ProductionProjectState(runtime.conn)
    proj = state.conn.execute("SELECT * FROM projects WHERE project_id = ?", (project_id,)).fetchone()
    print(f"    -> Projekttitel: {proj['title']}")

    # Update scene mit OCC
    scene_id = "scene_01"
    new_version = state.update_scene(project_id, scene_id, {"script": "Intro voiceover"}, agent_id="writer_agent")
    print(f"    -> Szene aktualisiert, Version: {new_version}")

    # 3. Multitrack Timeline Engine
    print("[3] Teste MultitrackTimelineEngine...")
    timeline = MultitrackTimelineEngine(project_id)
    track_id = timeline.add_track("video", "V1 Primary Video")

    clip_id = timeline.insert_clip(track_id, "asset_01", start_frame=0, duration_frames=3600)
    print(f"    -> Clip hinzugefügt: ID {clip_id} auf Spur {track_id}")

    clip = timeline.get_clip(clip_id)
    print(f"    -> Clip Dauer in Frames: {clip['duration_frames']}")
    assert clip["duration_frames"] == 3600

    # 4. Quality Gates
    print("[4] Teste QualityGates...")
    _qg = QualityGates("dummy.mp4")
    print("    -> QualityGates Klasse erfolgreich initialisiert.")

    # 5. REA-Video Analyzer
    print("[5] Teste ReaVideoAnalyzer...")
    analyzer = ReaVideoAnalyzer()
    dna = analyzer.extract_style_dna({"style_dna": {"pacing": "fast", "mood": "cinematic"}})
    print(f"    -> REA-Video Analyzer erfolgreich getestet. Extrahierte Style DNA: {dna}")

    print("\n=== ALLE VERIFIKATIONEN ERFOLGREICH ABGESCHLOSSEN ===")


if __name__ == "__main__":
    verify_all()

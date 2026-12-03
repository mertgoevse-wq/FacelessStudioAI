import subprocess
import sys
import json
import os

def run_pipeline(prompt: str):
    print(f"[*] Starting Faceless Studio AI Pipeline for prompt: '{prompt}'")

    # 1. Topic Analyzer & Research Agent
    print("[1/5] Running GitHub Research Agent...")
    subprocess.run([sys.executable, "scripts/github_research.py"], check=True)

    # 2. TTS & Audio Agent
    print("[2/5] Generating Voiceover Audio...")
    subprocess.run([sys.executable, "scripts/tts_engine.py"], check=True)

    # 3. Shot Planner & Manifest Generator
    print("[3/5] Creating Project Manifest...")
    subprocess.run([sys.executable, "scripts/create_manifest.py"], check=True)

    # 4. Animation & Render Agent
    print("[4/5] Pipeline assets ready.")

    print("[5/5] Pipeline completed successfully. Output files generated in output/")
    print(json.dumps({
        "status": "success",
        "manifest": "output/manifest.json",
        "audio": "output/voiceover.mp3",
        "repos": "output/repos.json"
    }, indent=2))

if __name__ == "__main__":
    prompt = sys.argv[1] if len(sys.argv) > 1 else "5 New GitHub Repositories Every AI Developer Should Know"
    run_pipeline(prompt)

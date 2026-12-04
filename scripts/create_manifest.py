import json
import os


def create_manifest():
    manifest = {
        "title": "5 New GitHub Repositories Every AI Developer Should Know",
        "format": "vertical",
        "resolution": {"width": 1080, "height": 1920},
        "fps": 30,
        "duration_seconds": 60,
        "character": "Sascha",
        "voice": "output/voiceover.mp3",
        "repos": "output/repos.json",
        "status": "ready_for_render"
    }
    os.makedirs("output", exist_ok=True)
    with open("output/manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print("Project manifest created successfully at output/manifest.json")

if __name__ == "__main__":
    create_manifest()

# Studio UI QA harness

`studio_ui_check.py` is the tracked Playwright smoke test for the Studio
timeline. It uses the real HTTP API and the real web UI; it does not mutate the
project's `data/` directory when you follow the isolated-server steps below.

## Requirements

- A running Studio server at a loopback address.

- FFmpeg/ffprobe on `PATH`.
- At least **3 video assets** and **1 audio asset** in that server's data
  directory (the harness discovers them via `/api/studio/assets`). The tracked
  generator below creates them from FFmpeg without private media.
- Python Playwright and a Chromium build:

```bash
.venv/Scripts/python.exe -m pip install -r requirements-optional.txt
.venv/Scripts/python.exe -m playwright install chromium
```

## Isolated server

Run these commands from the repository root in Git Bash. The generator creates
its own colored clips and tone; no leftover `.tmp/preview_data` is required.

```bash
rm -rf .tmp/qa_data .tmp/qa_fixtures
FACELESS_DATA_DIR="$(pwd)/.tmp/qa_data" STUDIO_PORT=8137 \
  .venv/Scripts/python.exe -c "import sys; sys.path.insert(0,'scripts'); \
  from providers.entry import build_app; import uvicorn; \
  uvicorn.run(build_app(), host='127.0.0.1', port=8137, log_level='warning')"
```

Keep that server running in its own terminal, then import the generated
fixtures through the real API:

```bash
.venv/Scripts/python.exe scripts/qa/make_fixtures.py \
  --base http://127.0.0.1:8137 \
  --work .tmp/qa_fixtures
```

Do not point the harness at the real `data/` directory unless you intend to
create QA projects there.

## Run

```bash
.venv/Scripts/python.exe scripts/qa/studio_ui_check.py \
  --base http://127.0.0.1:8137 \
  --out .tmp/qa
```

## ComfyUI local image check

`comfy_check.py` uses only the Studio HTTP API. It reads the ComfyUI status,
creates a disposable project, submits one job with the first installed
checkpoint, waits for the import and verifies the stored image with Pillow. It
requires a running local ComfyUI with a checkpoint and a Studio process that
points at the same server (`FACELESS_COMFY_URL`, default
`http://127.0.0.1:8188`). Use an isolated data directory so the QA project and
asset stay out of real data.

```bash
FACELESS_DATA_DIR="$(pwd)/.tmp/comfy_qa_data" STUDIO_PORT=8140 \
  .venv/Scripts/python.exe -c "import sys; sys.path.insert(0,'scripts'); \
  from providers.entry import build_app; import uvicorn; \
  uvicorn.run(build_app(), host='127.0.0.1', port=8140, log_level='warning')"

.venv/Scripts/python.exe scripts/qa/comfy_check.py \
  --base http://127.0.0.1:8140 \
  --out .tmp/comfy-check-$(date +%F).json
```

The output records the ComfyUI version, device, checkpoint, job time, requested
size and the stored pixel size. A CPU-only run can take minutes per image. The
harness does not start ComfyUI or download a model; select an installed,
license-approved checkpoint in the Studio Crew panel first.

Optional synthetic media drop (a real MP4 file is read locally and sent through
a browser `DataTransfer`; this is not an OS Explorer drag):

```bash
.venv/Scripts/python.exe scripts/qa/studio_ui_check.py \
  --base http://127.0.0.1:8137 \
  --out .tmp/qa \
  --media .tmp/qa_fixtures/fixture_red.mp4
```

The command exits `0` only when every viewport passes. It exits `1` on a failed
layout check, assertion, console error or page error, and `2` when Playwright,
the browser or a required argument is unavailable.

## Output

- `ui_check.json` in `--out` (default `.tmp/qa/`).
- Per viewport: `ui_<width>x<height>_before.png`,
  `ui_<width>x<height>_after.png`, `ui_<width>x<height>_reload.png`.
- With `--media`: `ui_drop_<width>x<height>.png`.
- `ui_<width>x<height>_simple.png` and `ui_<width>x<height>_live.png`
  capture the project across workspace changes. The test verifies a recorded
  timeline edit, sequence sync, and persistence of the selected workspace
  on reload. At 1280×720 it also verifies a real render, a downloaded video,
  and fullscreen entry and exit.

The JSON records measured panel geometry, clip counts, drag/trim values,
persisted values, screenshots, drop metadata and collected browser errors.

## Live crew verification

`live_crew_draft.py` is the tracked HTTP-only repeatable check for the real
two-provider crew path. It creates one QA project, runs the five roles with
`parallel=true`, polls the persisted draft, and fails unless the result has
five roles, at least two providers, overlapping writer/researcher and
cinematographer/sound timestamps, `role_applied=true`, no role fallback, and
`cost_status=free` with no reported cost for every result.

```bash
.venv/Scripts/python.exe scripts/qa/live_crew_draft.py \
  --base http://127.0.0.1:8080 \
  --expect-providers nvidia_nim,pollinations \
  --out docs/mission/live-parallel-draft-repro.json
```

It never reads credentials and does not select a model or provider itself;
the live Studio's zero-cost role routing remains authoritative. It creates a
project in the target server's data directory, so use it only when that side
effect is intended.

`--expect-providers` is optional; pass the known free pair when a report is
meant to assert the exact provider identity rather than only the count.

## Cleanup

```bash
rm -rf .tmp/qa_data .tmp/qa_fixtures
```

Stop the server with `Ctrl+C` in its terminal. The harness never stops a server
it did not start.

## Project sources

- [rea-video](https://github.com/JuneYaooo/rea-video) and [Capsule Cinema](https://github.com/JuneYaooo/capsule-cinema)
- [OmniRoute](https://github.com/cheaper-inference/OmniRoute) and [OpenAI Codex](https://github.com/openai/codex)
- [FFmpeg](https://github.com/FFmpeg/FFmpeg), [Remotion](https://github.com/remotion-dev/remotion) and [Playwright Python](https://github.com/microsoft/playwright-python)
- [VIDEO.md package](https://pypi.org/project/videomd/)

# Vendored film stack

These are the MIT-licensed sources the Studio's local film path builds on.
They are pinned in [`PINNED.json`](PINNED.json). Nothing here calls a paid
service, and no model weights are included.

| Folder | Source | What the Studio uses |
|---|---|---|
| `higgsfield-video-engineer/` | [higgsfield-ai/higgsfield-video-engineer](https://github.com/higgsfield-ai/higgsfield-video-engineer) | The WebGPU path tracer (`skills/code-based-films/engine`), its skill notes and licence. The Studio drives it through `scripts/studio/code_film_render.mjs`. |
| `higgsfield-skills/` | [higgsfield-ai/skills](https://github.com/higgsfield-ai/skills) | The faceless-video and prompt-engineering references used to shape the shared look language and the faceless-video constraints. MCSLA itself comes from OSideMedia; no Higgsfield CLI or account is vendored. |
| `mcsla/` | [OSideMedia/higgsfield-ai-prompt-skill](https://github.com/OSideMedia/higgsfield-ai-prompt-skill) | A short, attributed summary of the Model, Camera, Subject, Look, Action formula. The formula is implemented in `scripts/studio/film_style.py`. |
| `unslop-anything/` | [erkamyaman/unslop-anything](https://github.com/erkamyaman/unslop-anything) | `detect.js`, `tells.md`, `styles.md` and `treatment.md`. Used as a deterministic review rule set for the Studio UI and for output copy QC. |
| `web/studio/workflows/open-higgsfield/` | [pyoonpyoon/open-higgsfield](https://github.com/pyoonpyoon/open-higgsfield/tree/ccaf07ba4efc6f57ebf5bd54fd0788f869b6ecd7/workflows) | ComfyUI editor workflows for a new still angle, an image-to-video camera move and a reshoot. Download from Studio's Crew panel and open in a local ComfyUI with the required checkpoints. |
| optional engines | [Chatterbox](https://github.com/resemble-ai/chatterbox), [OpenWhispr](https://github.com/OpenWhispr/openwhispr), [Open Generative AI](https://github.com/Anil-matcha/Open-Generative-AI) | Integration adapters only; no source or weights are vendored. Chatterbox is preferred when its local model exists, OpenWhispr uses a user-supplied local faster-whisper model, and Open Generative AI only probes a local Wan2GP MCP endpoint. Paid cloud routes are not wired. |

## Setup

The code-film renderer needs Node 22.12 or newer, Chrome or Edge, and the two
packages pinned in its `package-lock.json`:

```bash
cd vendor/higgsfield-video-engineer/skills/code-based-films/engine
npm ci
```

`node_modules/` is a local install and is not part of the source pin. The
Studio reports a missing install as a concrete setup step in the film engine
status.

LTX-Video and Wan2.1 are not vendored as code. They are reached through a
loopback ComfyUI server and its built-in nodes; the model files stay in the
user's ComfyUI `models/` folders. Their own licences ship with those
checkpoints and must be checked before redistribution.

Open-Higgsfield was read as an architecture reference only. It is a paid
platform client (`id:secret` plus a hosted generation API), and it has no
licence file in the pinned tree, so no code from it was copied and no paid
route was added. Its catalog/one-prompt idea is implemented independently in
Studio.

## Local changes

- `scripts/studio/code_film_scene.mjs` builds deterministic paper/felt sets and
  camera moves for the path tracer. The vendored engine itself is unmodified.
- `scripts/studio/code_film_render.mjs` wraps the engine, renders a frame
  directory and closes Chrome with a bounded shutdown.
- `scripts/studio/film_style.py` turns the MCSLA notes into the five shared
  looks and a prompt compiler.
- `scripts/studio/film_qc.py` applies the output side of the unslop rules.

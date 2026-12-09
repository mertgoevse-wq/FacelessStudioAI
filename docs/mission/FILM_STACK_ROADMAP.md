# Local film stack: next improvements · 09.12.2026

This is the ranked list after the live-crew advert, the Flow mini browser and
the measured code-film run. The order weights quality per euro and per hour,
not novelty.

## What "Higgsfield quality" actually needs

Higgsfield-class output is photoreal generative video from a learned motion
model, not a path tracer. On this machine the honest routes are:

1. **Google Flow (hosted Veo/Omni) in the mini browser.** Best quality, but it
   needs a signed-in Google account and credits, and Flow has no documented
   agent API. The browser and the prompt handoff are ready; generation stays
   manual.
2. **Wan2.1 1.3B locally on an NVIDIA GPU with at least 8 GB VRAM.** Free
   weights (Apache-2.0), already wired through ComfyUI. This Intel Iris Xe has
   no CUDA and the machine has 4.0 GB free, so it is not installable here.
3. **A rented CUDA GPU** running Wan or LTX. This would reach the look, but it
   is a paid route and violates the 0-EUR policy.

There is no zero-cost, CPU-only route to that look. Code film is the best local
look that is actually renderable here, and `standard` is its highest practical
tier for a 10 s spot.

## 1. Run Wan2.1 1.3B on a CUDA machine

**Why.** Code film is a deliberate paper/felt look. It cannot produce the
photoreal motion that "Higgsfield quality" means. Wan2.1 T2V 1.3B is
Apache-2.0 and is already wired through the ComfyUI graph; only the weights
and a CUDA GPU are missing. This is the highest quality jump available without
a paid account.

**Blocked here.** Intel Iris Xe, no CUDA; 4.0 GB free against 2.84 GB diffusion
plus the umt5 encoder and VAE, and a practical need for 8 GB VRAM.
`scripts/setup/install-wan21-cuda.ps1` checks the machine and downloads only
with an explicit `-Download` flag.

## 2. Make the Flow browser a one-click shot pipeline

**Why.** Google Flow is the only route on this machine to hosted Veo/Omni
quality. The mini browser now starts headless, shows the real page, accepts
mouse and keyboard input and imports a download. The next gain is speed:
paste the selected shot prompt, wait for the result, detect the download and
place it on the timeline without a manual file picker.

**Next concrete step.** Add a `send_prompt` action that focuses the Flow prompt
box, pastes the shot text and clicks Generate. Keep generation manual until
the account and credit behaviour are understood.

## 3. Chatterbox Multilingual for German and English

**Why.** Piper is intelligible but flat. Chatterbox is the closest local
voice to the ElevenLabs texture the brief asks for, and the multilingual model
supports `de` and `en`.

**Blocked here.** The multilingual files are 3.2 GB (`t3_mtl23ls_v2` 2.14 GB,
`s3gen.pt` 1.06 GB, `ve.pt`, tokenizer, conditionals) plus an isolated
Python 3.12 runtime. The machine has 4.0 GB free. Installing it would leave no
working margin. `scripts/setup/install-chatterbox.ps1` refuses below 7 GB and
prepares the exact files; `chatterbox_worker.py` is ready and both scripts
parse cleanly, but nothing was downloaded.

## 4. Adaptive code-film quality

**Why.** Final (960x540, 48 spp) is not justifiable on this GPU for a full
spot: the live felt scene needed about 75 s per frame and was stopped after
two frames; 236 frames would take roughly 5 hours. Standard (640x360, 20 spp)
measured about 10-12 s per frame: 240 frames took 16:30 min. Use final only
for a hero still or a single short shot, and let the server pick standard for
the whole film.

**Next concrete step.** Add a `quality=auto` mode with a frame budget and a
per-shot override, then record the chosen tier in the provenance.

## 5. Sound profiles with automatic ducking

**Why.** A silent film reads as a draft. The new `sound_bed.py` turns the
existing template sound directions into deterministic local beds. The advert
uses the `felt-paper` profile (felt piano C3, crotales, paper room tone).
The next step is a side-chain duck under the voice and a loudness target in
the render, not a generic music loop.

## 6. Review gate: ASR, contact sheet and a human pass

**Why.** QC catches black frames, freezes, loudness and copy, but not taste or
a mispronounced word. The local Whisper base model is now available
(`models/whisper-base`) and transcribed the advert; it heard “Faiselstudio”
and “Fällen” in the mix, while the isolated brand line came back as “Faceless
Studio”. The transcript now sits next to the loudness report. One human
view/listen is still required before publishing; the agent only saw four
frames.

## 7. Character and set continuity across shots

**Why.** The live shot plan repeats paper, felt and warm side light, but each
code-film shot is built independently. A shared reference image or a fixed
seed per set would make multi-shot films feel like one place. The five shared
looks are the right base; continuity metadata is the missing layer.

## Do not add

- Paid MuAPI/Open-Higgsfield routes. The project policy is zero-cost and the
  licences are not cleared.
- Automatic Flow generation without the user present. It spends the user's
  Flow credits and the account terms are not an API contract.
- A second timeline path for imported Flow clips. The normal media import and
  `place_storyboard` path already keeps undo, provenance and QC.

# AURA ONE QA repair — durable copy

This directory keeps the reconstructed AURA QA media outside the disposable
`.tmp` tree. The cleanup on 2026-12-05 removed five AURA QA assets and the
original render from `.tmp/cinema-director-qa/production`; the surviving final
was `artifacts/productions/aura_one_commercial.mp4`.

## What is here

- `media/` — five reconstructed source assets (one WAV, four MP4 clips).
- `renders/render_3654545b83.mp4` — the reconstructed render. It is byte-identical
  to the surviving final, not to the lost original render.
- `SHA256SUMS.txt` — hashes for every file above.

## Measured facts

- Surviving final and reconstructed render SHA-256:
  `4a03088bb6bb46e16d81f171fe3e4485c5479c81ea49dd226ade7ec3f6f5f9f4`
- Duration: 16.708 s, 1080×1920, 24 fps, H.264/AAC, mono 96 kHz.
- Loudness: −20.0 LUFS integrated, true peak −10.4 dBFS.
- The lost original render was `d5e13db0…` at 3,505,101 bytes. It was not recovered.
- All five live asset URLs and the live render returned HTTP 200 on
  `127.0.0.1:64474` after the repair.

This is a partial repair, not an undo. The durable copies exist so a later
cleanup cannot remove the only remaining evidence.

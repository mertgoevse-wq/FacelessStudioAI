# AURA ONE QA repair — 05.12.2026

## What was lost

The cleanup of `.tmp/cinema-director-qa/production` also removed five AURA QA
assets and the original render. The original render was
`d5e13db0da0f17fb6691799d9a26b656cc2bc8656bd7f89a6ec8ace1cd25130b`
(3,505,101 bytes). It was not recovered. This was a partial cleanup failure,
not a safe deletion.

## What was recovered

Five assets were reconstructed from the surviving final
`artifacts/productions/aura_one_commercial.mp4` by re-cutting the source clips.
A durable copy now lives under
`artifacts/productions/aura_one_qa_repair/`:

- `media/` — five reconstructed assets.
- `renders/render_3654545b83.mp4` — reconstructed render.
- `SHA256SUMS.txt` — hashes for all files.

The reconstructed render is byte-identical to the surviving final
(`4a03088bb6bb46e16d81f171fe3e4485c5479c81ea49dd226ade7ec3f6f5f9f4`), not to
the lost original. All five live asset URLs and the live render returned
HTTP 200 on `127.0.0.1:64474` after the repair.

## Measured media facts

- Duration 16.708 s; 1080×1920; 24 fps; H.264/AAC; mono 96 kHz.
- Integrated loudness −20.0 LUFS; true peak −10.4 dBFS.
- The durable copy is outside `.tmp`, so a later temp cleanup cannot remove it.

## Remaining limitation

This is a partial repair. The original render and its exact byte content remain
lost. The AURA QA window is still open for inspection; its remaining profile/DB
lock prevents deleting the rest of `.tmp/cinema-director-qa`.

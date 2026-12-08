# MCSLA: Model, Camera, Subject, Look, Action

MCSLA is the video-prompt formula documented by O-Side Media in
[higgsfield-ai-prompt-skill](https://github.com/OSideMedia/higgsfield-ai-prompt-skill)
(MIT, pin `e90ed07753b879bb6be157a7cb12e3043a2cbe6f`). This file is a short
summary for the Studio, not a copy of that skill.

| Letter | Layer | What it answers | Studio field |
|---|---|---|---|
| **M** | Model | Which model or renderer will draw the shot? | Engine choice: code film, LTX-Video or Wan2.1 |
| **C** | Camera | Shot size, lens, angle and exactly one move | `PromptSpec.camera` |
| **S** | Subject | One concrete, visible subject | `PromptSpec.subject` |
| **L** | Look | Texture, light, grade and aspect | `PromptSpec.look`, locked per production |
| **A** | Action | One observable change during the shot | `PromptSpec.action` |

## The rules the Studio implements

1. **One camera move per shot.** A dolly in and an orbit in the same prompt
   give the model two incompatible instructions.
2. **One subject, described by what can be photographed.** "A paper
   lighthouse with a torn edge" beats "a stunning coastal scene".
3. **Lock the look across the production.** Every shot receives the same
   palette, texture, light and grade; only framing and action change.
4. **Write the action as a change.** "The lamp turns once" gives the model a
   start state and an end state.
5. **Keep the prompt short.** The compiler caps the prompt at 1,400
   characters and each subject/action block at 260/220 characters.
6. **No marketing adjectives.** The `SLOP_PHRASES` list is shared by the
   prompt compiler and the output QC, so a phrase that is rejected in the
   prompt is also flagged if it reaches narration or on-screen copy.

## Mapping to the code

`scripts/studio/film_style.py` implements the compiler:

- `LOOKS` holds the five shared look locks: `paper-diorama`,
  `editorial-collage`, `felt-storybook`, `noir-stage`, `product-studio`.
- `compile_prompt()` cleans production labels and timecodes, splits the first
  sentence into subject and action, rotates shot sizes and lenses, and emits
  `Camera: ... Subject: ... Look: ... Action: ...`.
- `shot_prompts()` compiles a whole shot plan with one look and one aspect.
- `visual_language()` returns the stable block the UI shows and the run
  stores.

The code-film renderer reads the same look keys and palettes, so a production
does not drift between a paper-diorama prompt and a noir render. LTX-Video and
Wan2.1 receive the compiled prompt through ComfyUI's built-in text encoders.

## Attribution

The formula and the upstream examples are by O-Side Media, licensed MIT; see
[`LICENSE`](LICENSE). This is an independent project and is not affiliated
with or endorsed by Higgsfield, O-Side Media or the model vendors.

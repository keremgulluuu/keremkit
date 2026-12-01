# Verification Levels

**Claude does not look at pictures unless the user asks.** Taking a screenshot, rendering a frame to look at it, or opening a frame, contact sheet, render, preview, still or the HTML preview is forbidden by default - also "just to be sure", also after a build, also when a reference in this skill speaks of comparing frames. The check is numbers (Level 0); the eye is the user's (review checklist, `qc.md`).

Looking is allowed only when:
1. **The user asks to look** in this request, in their own words ("ekran görüntüsü al", "karelere bak", "take a look") -> Level 1.
2. **The user gives a free hand** ("kafana göre takıl", "serbestsin", "doğaçlama git") -> Level 1, for that job only. Being asked to build, fix, check the numbers, continue, or not to ask questions is not a free hand.
3. **The user hands over the picture as input** (attaches it, names the file or reference video to copy / learn from): that input may be opened, once; Claude's own result still may not.
4. `verification.screenshots` is `free` (set only when the user says so for good).

`keremkit.py preflight ... --request` prints `LOOK forbidden` / `LOOK allowed` from the user's words; that line decides. A permission ends with the job. Rendering pictures **for the user** (previews, `still.png`, frames for the storyboard, compare images) stays normal work: written, measured by the tools, sent - not opened.

Why: one image costs many times the tokens of the same facts as numbers, and most problems (overflow, position, timing, missing fonts) show up in numbers.

## Level 0 - numbers (always, unasked)

Append to the batch that made the change:

| Question | Operation |
|---|---|
| Structure, order, timing right? | `comp.info` |
| Inside frame / safe area? | `layer.bounds` (comp-space corners) vs safe rect |
| Text fits? | `text.measure` |
| Motion right at the right time? | `comp.sample` at 3-5 times, only relevant layers |
| Anything missing? | `font.list_missing`, `footage.list_missing` |
| Cut timeline consistent? | `comp.info`: placements end-to-start, no gaps/overlaps |
| Build finished? | `qc.py ae-postcheck` (banned files, heavy effects outside `HVY_`, rig, colours, spacing - `qc.md`) |

Safe rect for comp W x H and ratio r (`standards.safe_area.title`, e.g. 0.90): x in [W(1-r)/2, W(1+r)/2], y in [H(1-r)/2, H(1+r)/2]. For 9:16 also subtract `standards.vertical_ui_margin_px` (top/bottom/left/right).

## Level 1 - economical look (only with `LOOK allowed`)

1. Measure first: `ae_render_frame` with `analyze: true`; read only the numbers (edge bands, content bounds, coverage). Do not open the PNG.
2. If the numbers do not answer the question, or the user wants a visual judgement: open **one** image.
   - A moment: one frame, small (`contactSheet` with `thumbWidth` = `verification.economic_thumb_width`, default 480).
   - Motion: up to `verification.motion_max_frames` (6) `times` + `contactSheet {thumbWidth: 320}` -> open only the sheet.
3. Fix, re-verify with Level 0. Never reopen the same frame without a change in between.

## Level 2 - full quality (only on a second, explicit request)

Full-resolution frame(s) or a large contact sheet (thumbWidth 960-1280). Keep `colorManaged: "auto"`; report any `colorWarning`. Still the fewest images possible.

## Not verification

- Library `preview.png` and `still.png` - written, never opened.
- Final renders (`render.*`) - output, not checks.

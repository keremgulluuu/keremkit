# Quality control

Before a final render (and on "check everything"): `qc.mode` decides - `auto` (always run), `ask` (offer once per render, default), `off`.

## In After Effects (numbers only, one or two batches)

| Check | Operation | Issue when |
|---|---|---|
| Missing fonts | `font.list_missing` | anything listed |
| Offline footage | `footage.list_missing` | anything listed |
| Expression errors | `project.find_layers` + `layer.info summary` on suspects | error text present |
| Safe areas | `layer.bounds` for TXT_/SUB_/UI_/ICN_ layers at their mid time | outside title-safe |
| Gaps / overlaps | `comp.info` of the main comp | holes between clips, layers past the comp end |
| Text spelling | read text layer contents (`project.find_layers type: TextLayer`, contents from `layer.info summary`) | typos, wrong names (use the glossary) |
| Work area | `comp.info` | work area shorter than the edit |
| Names | layer/comp names vs `_keremkit/names.tsv` (`keremkit.py map name`) | the same thing under two names, or a name outside `standards.md` |
| Motion blur | switches of animated layers vs `motion.blur` (`motion-blur.md` §5) | off while the preference is `always`; layer switch in an Advanced 3D comp |
| Optimization | `HVY_` comps, `PLT_` layers, draft leftovers (`optimization.md` §9) | wrong heavy fps, Preserve frame rate off, collapsed `HVY_` layer, frame blending on; plate missing/stale/wrong alpha, `HVY_` and `PLT_` both visible; Draft 3D, effect switches off or proxies left on |
| Motion rig | animated layers' own Transform keys vs `motion.transform_rig` | element keys on its own Position/Scale/Rotation/Opacity while the rig is `parent_null` |

## AE postcheck - the gate before "done" (every AE build, unasked)

`ok:true` from a batch only says the ops ran. Before an AE build is called done:

1. `ae_project_export_json(outPath=<project>/_keremkit/export.json)`, then
   `qc.py ae-postcheck <export.json> --comp <main comp> [--style SLUG] [--samples s.json] [--bounds b.json --min-gap PX --edge PX --size WxH]`.
2. Checks:
   - **FAIL** a banned SFX file in the project.
   - **FAIL** a heavy effect (glows, CC Force Motion Blur, RSMB, CC Glass, Displacement, Fractal Noise, Particular, Element...) in a comp that is not inside an `HVY_` comp while `optimize.mode` is on.
   - **FAIL `OWN_TRANSFORM_KEYS`** keys on an element's own Position / Scale / Rotation / Opacity / Anchor while `motion.transform_rig` is not `direct`. Only `NULL_` / `CTRL_` nulls, `ADJ_`, `CAM_`, `LGT_` layers may be keyed; elements move through a parent null, an ADJ_ layer or an extra Transform effect (`standards.md`).
   - **FAIL `LABEL_NONE`** a layer with colour label None; WARN `LABEL` a label that differs from `organize.labels` for the layer's prefix.
   - **FAIL `NESTED_DEPTH`** a comp nested deeper than `--max-depth` (default 2: main -> one precomp). The insides of comps starting with `--allow-nested` (default `LIB_`) are free. WARN `PARENT` a parent that is not a `NULL_` / `CTRL_` rig.
   - **FAIL `PLACEHOLDER_SHAPE`** a layer named as an icon / logo / app (`ICN_`, `..Icon`, `LOGO_`, `APP_` ...) that is one flat rectangle / ellipse / solid (plates, mattes, shadows, glows and rig nulls are skipped). **FAIL `PLACEHOLDER_IMAGE`** a used PNG/JPG up to 600 px that is only a plain filled shape. Fix = the real icon, not a new layer name (`design-review.md` 3).
   - WARN `AI_GLYPH` (long dash, arrow or sparkle glyph in a text layer), `AI_LAYOUT` (3+ stacked centred texts + a pill button) while `design.ai_check` is not `off` (`design-review.md` 2).
   - WARN an `HVY_` comp not at `optimize.heavy_fps`; a sampled colour far from the style palette (CIE dE > 12); overlaps, gaps below the minimum, elements too close to the frame edge; with `--subject subject.json` an element covering the subject (`design-plan.md` 0c).
   - Many lines: the first line per list counts them by check (`FAILS by check: ...`); `--max-lines` prints more.
3. Colour and spacing need two small files from ONE batch: `comp.sample` at the rest frame of each `TXT_`/`UI_` layer -> `[{"layer","rgb"}]`; `layer.bounds` -> `[{"layer","left","top","width","height"}]`. Sample after the whole effect chain (fill -> toner -> contrast -> glow): the measured colour is what the viewer sees.
4. Any FAIL: fix it (or ask, when the fix changes the look) and run it again. "Done" only with no FAIL; WARN lines go to the user in the review checklist below.

## On the rendered file

`qc.py check <render>` -> one line per issue with its time: `BLACK`, `FROZEN`, `SILENCE` (long), `LOUDNESS` (off target), `TRUE_PEAK` (clipping risk), then a verdict line.

Intended black (fade to black at the end) and intended silence are fine - judge by position (start/end) and tell the user only real problems.

## Report

```
Kontrol: 2 sorun
- 00:41 - "SUB_Captions" title-safe dışına taşıyor (alt kenar)
- Ses -17.2 LUFS (hedef -14) -> normalize edeyim mi?
```

Fix what is mechanical (loudness, safe-area offsets) after one confirmation; spelling and content fixes are shown and asked.

## Review checklist (after every bulk update - always)

A bulk update = one job that added or changed several elements, clips or keys. Claude cannot judge the result by eye, so the user gets exactly where to look and what to look for:

```
Kontrol etmen gerekenler:
1. SCN_Main 52:00-54:15 - tedarik çizgileri: ışık noktaları çizginin üstünde mi, çıkış 54:15'te bitiyor mu?
2. SCN_Main 01:10:12 - iPhone ekranı: köşeler çerçeveye oturuyor mu, kenarda boşluk var mı?
3. PRE_Card_03 00:00-00:20 - giriş: diğer kartlarla aynı hızda mı?
```

- One line per check: comp or sequence name + time (with frames, `mm:ss` or `mm:ss:ff`) or range + the element + the concrete question.
- Every changed element gets at least one line; risky spots (new rigs, matched timing, things measured by numbers only) first.
- Put the same list into the session report and the project's `_keremkit/log.md` line (`project-map.md`).

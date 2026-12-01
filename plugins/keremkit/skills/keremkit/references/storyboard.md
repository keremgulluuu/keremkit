# Storyboard preview - show it before building it

## 0. The template is locked

"Önizleme", "preview", "storyboard", "HTML" = always this one template (`TEMPLATE v1` inside `storyboard.py`). Claude fills `scenes.json`; the page itself is never written, edited or replaced.

- **Not allowed:** hand-written HTML / CSS / JS, a second player, an "animatic" page, another layout, extra panels, changing the built file, an own script that generates the page, fields or values outside `storyboard.py vocab` (`check` = ERR).
- **The only exception:** the user's own words in this request ask to leave the template ("şablonun dışına çık", "bu sefer farklı bir HTML yap"). A liked earlier page, a complex idea, a 3D camera or a free hand for the design is not such a request: show what the vocabulary can show and put the rest into the scene's `note`.
- **Fixed parts, every time:** header (title, size, fps, length) · stage · scene list + scene note + keys on the right · timeline with scene blocks and transition marks · play, speed, loop, safe areas, grid, layer names. Same colours, same place.
- **Fixed content of a scene:** a real background (the user's video frame as `footage`, or `bg`), the elements as real pictures (`image` with `item` or `src`), the texts and counters, one short `note`. Simple but visible: no empty boxes, no rebuilding of the whole video.
- **Gate:** `storyboard.py verify <file>.html` must print `OK` before the path goes to the user.

Before a design with several scenes or transitions is built in After Effects, the user can see it as a small HTML player: the scenes, their timing, what moves and how the scenes join. Claude writes only a short `scenes.json`; `storyboard.py build` turns it into the player. Claude never opens the HTML or takes screenshots of it - the user looks.

Why: building blind in AE costs many batches and a wrong idea is found only at the end. A scene list costs a few hundred tokens, fixes the idea, and becomes the build plan.

Preference `design.preview` (null = never asked):
- `ask` - offer it once per design ("Önce sahneleri tarayıcıda göstereyim mi? (düşük maliyet)").
- `always` - make it after every plan, before any AE call.
- `off` - never.
Ask once, after the first `design-plan.md` plan with 2+ scenes or a transition: "Before building, I can show the scenes and transitions as a simple preview in your browser (low cost, not the final look). Always / Ask each time / Never?" -> `always` / `ask` / `off`. A user asking for a preview gets one whatever the preference says.

## 1. Where

`<project folder>/_keremkit/storyboard/scenes.json` (+ `scenes.html`). No project yet: `<paths.projects>/<name>/_keremkit/storyboard/`. Versions: `scenes_v2.json` when the user asks for a different idea; small changes edit the same file.

## 2. Write the scene list

1. `storyboard.py new -o <dir>/scenes.json --parts "Hook: ..." "Counter: ..." --format 9x16 --style SLUG` - comp size / fps, palette, fonts and layout tokens come from the style and preferences; one scene per plan part.
2. Fill it from the approved plan (`design-plan.md`) and the style. `storyboard.py vocab` prints every allowed value in 5 lines; use only those - the player and the AE build both know them.
3. `storyboard.py build <dir>/scenes.json --lang tr` (the user's language: `en` / `tr`; default = the language preference). `build` runs `check` first and writes nothing on `ERR`; every picture is embedded, scaled to its layer, so the page works on any device.
4. `storyboard.py verify <dir>/scenes.html` -> `OK`. Then tell the user the HTML path in one line and how to answer ("sahne 2 daha uzun", "geçiş 1 flash olsun"). Wait for the answer; change the JSON, build again.

Edits are made with small JSON edits, never by rewriting the file.

## 2b. Pictures - real ones, always

| In the scene | How |
|---|---|
| A library element | `{"type": "image", "item": "UI-028", "w": 620, ...}` - its finished state `still.png` (`previews.md` -> The finished still), transparent, at that place. Give `w` or `h`; the other side follows |
| A picture, logo, sticker, B-roll still | `{"type": "image", "src": "img/logo.png", "w": 300}` (path relative to the JSON) |
| The video behind | `storyboard.py frames VIDEO --times 0.8 4.2 -o <dir>/img` -> `{"type": "footage", "src": "img/..."}`; one frame per scene, at the scene's time in the video |

- An item without `still.png`: the settled tile of its preview is shown on its grey ground (`WARN`). Neither exists: `ERR` - make the still first; never a box in its place.
- An `image` without a picture, a missing file, a web address or a video file is an `ERR`. A `box` / `circle` / `line` named as an icon, logo or app (`ICN_`, `LOGO_`, `APP_` ...) is an `ERR` (`PLACEHOLDER_SHAPE`).
- The pictures are for the user; Claude does not open them (`verification.md`).

## 3. The format

```json
{"kind": "keremkit-storyboard", "version": 1, "title": "...",
 "comp": {"w": 1080, "h": 1920, "fps": 30},
 "tokens": {"colors": {"bg": "#0e0f14", "accent": "#ffc800"}, "fonts": {"titles": "Montserrat-ExtraBold"}, "layout": {}},
 "scenes": [
  {"id": "S1", "name": "Hook", "dur": 2.5, "bg": "bg", "note": "what happens, in the user's words",
   "layers": [
    {"id": "TXT_Hook", "type": "text", "text": "...", "x": 540, "y": 420, "size": 110, "font": "titles", "color": "accent",
     "in": {"anim": "mask-reveal", "t": 0.15, "dur": 0.6, "ease": "expoOut"},
     "out": {"anim": "fade", "t": 2.1, "dur": 0.3},
     "keys": [{"t": 0, "y": 420}, {"t": 2.5, "y": 400, "ease": "linear"}]},
    {"id": "SUBJ", "type": "subject", "box": [240, 760, 840, 1920]},
    {"id": "FTG_Cam", "type": "footage", "label": "Camera"}],
   "transition": {"type": "push", "dir": "left", "dur": 0.5, "ease": "expoInOut"}}]}
```

- **Times** are seconds inside the scene. Scenes play one after another; a transition is **centred on the cut** (half its length at the end of one scene, half at the start of the next), the way an AE transition over the cut is usually placed.
- **Positions** are the layer centre in comp pixels, like an AE anchor at the centre. `layers[0]` is the top layer (AE layer 1).
- **Layer ids** are the AE layer names the build will use (`standards.md` prefixes: `TXT_ UI_ BG_ IMG_ ...`).
- **Colours / fonts** name a token (`"accent"`, `"titles"`) or give a value (`#hex`, a PostScript name). The player loads installed fonts by PostScript name; a missing font falls back to a system font - say so if it matters.
- **subject** (`design-plan.md` 0c box) marks where the person / product is; leave it out when the footage frame shows it.
- **Shapes:** `box` and `circle` take `fill` (or `color`). Fields starting with `_` are private notes and are ignored; any other unknown field is an `ERR`.
- **Counter:** `from`, `to`, `decimals`, `sep` (thousands), `prefix`, `suffix`, animated with `count-up`.
- `in` / `out`: `anim`, `t`, `dur`, `ease`, plus `dist` (slides, px), `from` (scale-in), `amount` (blur), `fade: false` (slide without fade).
- `keys`: free movement of `x y scale rot opacity`, each key eased in from the previous one. In AE these keys go on the layer's rig (`CTRL_` null / `ADJ_` / Transform effect), never on the layer's own transform.

## 4. What the preview is not

An approximation: glass is a CSS blur, glows, 3D, particles, motion blur and library items with effects are not drawn live (a library item is shown as its finished still). It is for timing, layout, order and the feel of transitions. Say this in the first message about it, once.

## 5. From preview to build

The approved `scenes.json` is the plan (`design-plan.md` §5): scene lengths and order, layer names, positions, in/out times, transition types and lengths are built as written. A change the build needs (a value that looks wrong in AE) is told to the user in one line, and the JSON is updated so the two stay the same. `qc.py ae-postcheck` still runs at the end.

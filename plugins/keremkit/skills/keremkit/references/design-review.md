# Designer pass - quality floor for every designed scene

Not a taste guide: colours, fonts, motion and layout come from the user's style. This is the floor below which nothing is shown as finished. An explicit instruction or a named style beats every line here.

Output: a short table in the plan and again in the report - scene · reference used · decision · why.

## 1. The pass

Before building (plan) and after it (numbers, `verification.md` level 0):

1. **Reference, not memory.** What does this thing look like in the real world (a system spinner, a selection box, an app panel, an app icon)? Order: the user's reference > the app's own files (icons inside its folders / libraries) > material on the user's disk > official documentation > a drawing from knowledge, and then say so in the report.
2. **Measure.** Proportions, corner radius, line weight, hex colours, counts (how many bars, how many rows), step of the animation - from the reference's files or values, compared as numbers with the built layers. "Looks similar" is not a result. Opening pictures needs `LOOK allowed`.
3. **Content test.** An effect or overlay is measured over light UI, dark UI and a photo (`comp.sample`), not over one of them.
4. **Hierarchy.** One main focus per moment; what is read second; everything else is removed.
5. **Last question, answered in writing:** would a careful product designer ship this scene? "No" -> list what is missing and fix it before saying done.

## 2. Default AI look - avoid unless the user or the style asks for it

Text:
- no long dash and no dash as a sentence splitter: end the sentence or use a comma;
- no eyebrow + huge title + grey subtitle + pill button stack; one calm line is usually enough;
- no arrow, sparkle or rocket glyphs as decoration;
- no Title Case On Every Word where the language writes sentence case;
- no stock marketing phrases ("all in one", "next level", "unlock"): a number, a name, a fact.

Picture:
- no purple-blue gradients, glass cards everywhere, neon edges or random sparkles without a reason in the subject;
- not everything centred with equal gaps: alignment and spacing follow the hierarchy;
- not the same spring on every element; interface parts do not wobble in size.

Sound: chosen by its measured character against the music, not by the file's name.

`qc.py ae-postcheck` WARNs on `AI_GLYPH` and `AI_LAYOUT`.

## 3. Never a flat shape in place of a real thing

Where an icon, logo, app symbol, file-type symbol or product picture belongs, a flat square, circle or rounded rectangle is never put there - in After Effects, in prepared images, or in the HTML preview.

1. Find the real one: library (`keremkit.py find`), the app's own files, `assets.py` (icons / logos), the brand's site.
2. None: draw it in detail from a reference (body, shading, inner detail, shadow).
3. Neither works: tell the user which one is missing. Never a silent shape.

Checks: `ae-postcheck` FAIL `PLACEHOLDER_SHAPE` / `PLACEHOLDER_IMAGE`; `storyboard.py check` ERR `PLACEHOLDER_SHAPE`. Renaming the layer to get past a check is the same mistake.

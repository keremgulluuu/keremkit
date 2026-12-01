"""2.6.0: locked storyboard template, finished stills, LOOK gate, placeholder / AI checks, audio-only cut, merge-wordless."""
import hashlib
import json
import os
import shutil
import subprocess
import sys

import pytest

from conftest import SCRIPTS, run
from test_v230 import export, kk, layer, set_prefs  # noqa: F401  (kk is a fixture)
from test_v250 import scenes, write

sys.path.insert(0, SCRIPTS)
import keremkit  # noqa: E402
import previews  # noqa: E402
import storyboard  # noqa: E402

needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")


def ff(*args):
    subprocess.run(["ffmpeg", "-y", "-v", "error", *map(str, args)], check=True)


def picture(path, size="40x30", color="red", alpha=False, box=None):
    """A plain colour picture; with box=(x, y, w, h) the colour only fills that box on a transparent ground."""
    if box:
        w, h = size.split("x")
        x, y, bw, bh = box
        ff("-f", "lavfi", "-i", f"color=c=black@0.0:s={size}:d=0.1,format=rgba", "-f", "lavfi", "-i",
           f"color=c={color}:s={bw}x{bh}:d=0.1,format=rgba", "-filter_complex", f"[0][1]overlay={x}:{y}:format=auto,format=rgba",
           "-frames:v", "1", path)
    else:
        ff("-f", "lavfi", "-i", f"color=c={color}:s={size}:d=0.1", "-frames:v", "1", path)
    return path


def item(home, iid="UI-001", still=None, preview=None, **meta):
    d = home / "library" / "items" / "ui" / f"{iid}_x"
    d.mkdir(parents=True, exist_ok=True)
    m = {"id": iid, "name": "X", "comp": f"LIB_{iid}_X", "size": [320, 180], "fps": 30, "duration": 3}
    m.update(meta)
    (d / "meta.json").write_text(json.dumps(m), encoding="utf-8")
    for src, name in ((still, "still.png"), (preview, "preview.png")):
        if src:
            shutil.copy(src, d / name)
    return d


def meta_of(d):
    return json.loads((d / "meta.json").read_text(encoding="utf-8"))


# ------------------------------------------------------------------ locked template
def test_template_is_pinned():
    """The player is locked. A wanted change = bump TEMPLATE_VERSION and the meta tag, then pin the new hash here."""
    assert storyboard.TEMPLATE_VERSION == 1
    assert hashlib.sha256(storyboard.PLAYER.encode("utf-8")).hexdigest() == TEMPLATE_SHA


TEMPLATE_SHA = "84070623093fb94c42b37668b58776cc67ab890f60ca5c4fe76998a30d16e8e6"


def test_verify_knows_the_template_from_other_pages(tmp_path):
    p = write(tmp_path, scenes(title="Baslik </title> x"))
    run("storyboard.py", "build", p, "--lang", "tr")
    html = tmp_path / "scenes.html"
    assert "OK template=v1" in run("storyboard.py", "verify", html).stdout
    html.write_text(html.read_text(encoding="utf-8").replace("--acc:#ffc800", "--acc:#00ff00"), encoding="utf-8")
    assert run("storyboard.py", "verify", html, check=False).returncode == 1
    own = tmp_path / "own.html"
    own.write_text("<!doctype html><html><body>mine</body></html>", encoding="utf-8")
    assert "FAIL" in run("storyboard.py", "verify", own, check=False).stdout


def test_fields_outside_the_template_are_errors(tmp_path):
    d = scenes(css="body{}")
    d["scenes"][0]["camera"] = 1
    d["scenes"][0]["layers"][0]["html"] = "<b>"
    d["scenes"][0]["layers"][0]["_why"] = "private note"
    d["scenes"][0]["layers"][0]["in"]["spin"] = 3
    d["scenes"][0]["transition"]["curve"] = 1
    out = run("storyboard.py", "check", write(tmp_path, d), check=False).stdout
    for part in ("ERR file: field 'css'", "ERR S1: field 'camera'", "ERR S1/TXT_A: field 'html'",
                 "ERR S1/TXT_A.in: field 'spin'", "ERR S1.transition: field 'curve'"):
        assert part in out
    assert "_why" not in out


def test_pictures_must_be_real(tmp_path, kk):
    d = scenes()
    d["scenes"][0]["layers"] += [
        {"id": "IMG_None", "type": "image", "w": 100},
        {"id": "ICN_Play", "type": "circle", "r": 40}, {"id": "AppIcon", "type": "box", "w": 9, "h": 9}]
    out = run("storyboard.py", "check", write(tmp_path, d), "--home", kk, check=False).stdout
    assert "ERR S1/IMG_None: image needs 'src'" in out
    assert "ERR S1/ICN_Play: PLACEHOLDER_SHAPE" in out and "ERR S1/AppIcon: PLACEHOLDER_SHAPE" in out
    d = scenes()
    d["scenes"][0]["layers"] += [
        {"id": "IMG_A", "type": "image", "src": "nope.png", "w": 100},
        {"id": "IMG_B", "type": "image", "src": "https://x.y/z.png", "w": 100},
        {"id": "IMG_C", "type": "image", "item": "UI-404", "w": 100}, {"id": "FTG", "type": "footage", "src": "cam.mp4"}]
    (tmp_path / "cam.mp4").write_bytes(b"x")
    out = run("storyboard.py", "check", write(tmp_path, d), "--home", kk, check=False).stdout
    for part in ("IMG_A: picture not found", "IMG_B: src is a web address", "IMG_C: library item 'UI-404' not found",
                 "FTG: '.mp4' is not a picture"):
        assert part in out


@needs_ffmpeg
def test_build_embeds_pictures_once_and_item_stills(tmp_path, kk):
    still = picture(tmp_path / "s.png", "200x100", box=(20, 20, 100, 50))
    item(kk, still=still)
    item(kk, "UI-002")
    big = picture(tmp_path / "big.jpg", "2000x1000", "blue")
    d = scenes()
    d["scenes"][0]["layers"] += [
        {"id": "UI_Card", "type": "image", "item": "ui-001", "w": 100, "x": 500, "y": 900},
        {"id": "UI_Card2", "type": "image", "item": "UI-001", "w": 150, "x": 500, "y": 900}]
    d["scenes"][1]["layers"] += [{"id": "IMG_Big", "type": "image", "src": str(big), "w": 400, "x": 1, "y": 1}]
    p = write(tmp_path, d)
    before = p.read_text(encoding="utf-8")
    out = run("storyboard.py", "build", p, "--home", kk).stdout
    assert "pictures=2" in out and "template=v1" in out
    html = (tmp_path / "scenes.html").read_text(encoding="utf-8")
    assert "file:///" not in html and str(big) not in html
    data = json.loads(html.split('id="kk-data">', 1)[1].split("</script>", 1)[0].replace("<\\/", "</"))
    L = data["scenes"][0]["layers"]
    assert L[1]["src"] == L[2]["src"] == "asset:0" and L[1]["h"] == 50 and L[2]["h"] == 75 and L[1]["fit"] == "contain"
    assert not any(k.startswith("_") for x in L for k in x)
    assert data["assets"][0].startswith("data:image/png") and data["assets"][1].startswith("data:image/jpeg")
    assert p.read_text(encoding="utf-8") == before                          # the scene list itself is not touched
    d["scenes"][0]["layers"][1]["item"] = "UI-002"                          # no still, no preview -> refused
    out = run("storyboard.py", "build", write(tmp_path, d), "--home", kk, check=False).stdout
    assert "UI-002 has no finished still" in out and "nothing written" in out


@needs_ffmpeg
def test_item_without_still_shows_its_settled_preview_tile(tmp_path, kk):
    frames = [picture(tmp_path / f"f{i}.png", "320x180", c) for i, c in
              enumerate(("black", "gray", "blue", "green", "yellow", "red"))]
    d = item(kk, preview_kind="animated", preview_times=[0, 1, 2, 3, 4, 5])
    W, H, _ = previews.build_sheet([str(f) for f in frames], str(d / "preview.png"))
    crop = previews.preview_tile(meta_of(d), str(d / "preview.png"))
    ff("-i", d / "preview.png", "-vf", f"crop={crop[2]}:{crop[3]}:{crop[0]}:{crop[1]}", tmp_path / "t.png")
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(tmp_path / "t.png"), "-vf", "scale=1:1,format=rgb24", "-f", "rawvideo",
                        "-"], capture_output=True).stdout
    assert r[0] > 200 and r[1] < 40 and r[2] < 40                           # the last (red) frame
    s = scenes()
    s["scenes"][0]["layers"].append({"id": "UI_C", "type": "image", "item": "UI-001", "w": 320, "x": 1, "y": 1})
    out = run("storyboard.py", "check", write(tmp_path, s), "--home", kk).stdout
    assert "WARN S1/UI_C: UI-001 has no still.png yet" in out and "OK errors=0" in out
    assert "still=0 preview_only=1 none=0" in run("previews.py", "stills", "--home", kk).stdout


@needs_ffmpeg
def test_frames_command(tmp_path):
    v = tmp_path / "v.mp4"
    ff("-f", "lavfi", "-i", "testsrc=s=320x180:d=1:r=30", "-pix_fmt", "yuv420p", v)
    out = run("storyboard.py", "frames", v, "--times", 0.2, 0.8, "-o", tmp_path / "img").stdout
    assert out.count("OK\t") == 2 and len(os.listdir(tmp_path / "img")) == 2
    assert run("storyboard.py", "frames", v, "--times", 9, "-o", tmp_path / "img", check=False).returncode == 1


# ------------------------------------------------------------------ when is it finished
def prop(match, *keys, **kw):
    return dict({"name": match, "matchName": match, "keyframes": [
        {"time": t, "value": v, "inInterpName": "bezier", "outInterpName": "bezier"} for t, v in keys]}, **kw)


def lay(name, *props, a=0.0, b=4.0, **kw):
    return dict({"name": name, "type": "AVLayer", "inPoint": a, "outPoint": b, "startTime": 0, "stretch": 100,
                 "transformGroup": {"properties": list(props), "groups": []}}, **kw)


def comp(name, *layers, cid=1, dur=4.0):
    return {"id": cid, "name": name, "type": "CompItem", "frameRate": 30, "duration": dur, "layers": list(layers)}


def test_still_time_after_all_keys_but_before_the_exit():
    c = comp("A", lay("CTRL", prop("ADBE Position", (0, [0, 0]), (1, [0, 100])), prop("ADBE Opacity", (0, 0), (0.5, 100),
                                                                                     (3, 100), (3.5, 0))))
    r = previews.settle({"items": [c]}, "A")
    t, n, basis = r["candidates"][0]
    assert r["keyed"] == 2 and 1.0 <= t < 3.0 and n == 2 and basis == "all"


def test_still_time_most_when_something_never_stops():
    c = comp("A", lay("CTRL", prop("ADBE Position", (0, [0, 0]), (1, [0, 100])), prop("ADBE Scale", (0, [50, 50]), (1.2, [100, 100])),
                      prop("ADBE Rotate Z", (0, 0), (4, 360))))
    t, n, basis = previews.settle({"items": [c]}, "A")["candidates"][0]
    assert 1.2 <= t < 1.5 and n == 2 and basis == "most"


def test_still_time_steps_holds_loops_and_layer_ends():
    steps = comp("A", lay("CTRL", prop("ADBE Slider", (0, 0), (0.5, 50), (1.5, 50), (2, 100))))
    assert 2.0 <= previews.settle({"items": [steps]}, "A")["candidates"][0][0] < 2.3       # the last step wins
    loop = comp("A", lay("CTRL", prop("ADBE Scale", (0, [90, 90]), (1, [100, 100])),
                         prop("ADBE Rotate Z", (0, 0), (1, 9), expression="loopOut('pingpong')")))
    r = previews.settle({"items": [loop]}, "A")
    assert r["endless"] == 1 and r["candidates"][0][2] == "most" and r["candidates"][0][0] >= 1
    gone = comp("A", lay("ONE", prop("ADBE Position", (0, [0, 0]), (1, [9, 9])), b=2.0),
                lay("TWO", prop("ADBE Position", (0, [0, 0]), (0.5, [9, 9])), b=4.0))
    assert 1.0 <= previews.settle({"items": [gone]}, "A")["candidates"][0][0] < 2.0         # both still on screen
    assert previews.settle({"items": [comp("A", lay("T"))]}, "A")["candidates"] == []


def test_still_time_reads_nested_comps_in_root_time():
    inner = comp("IN", lay("CTRL", prop("ADBE Scale", (0, [0, 0]), (1, [100, 100]))), cid=2)
    outer = comp("OUT", lay("IN", a=1.0, startTime=1.0, stretch=200, sourceId=2, b=6.0), dur=6.0)
    t = previews.settle({"items": [outer, inner]}, "OUT")["candidates"][0][0]
    assert 3.0 <= t < 3.3                                                   # starts at 1 s, runs at half speed
    assert "STILL" in run_still_time(outer, inner)


def run_still_time(*comps):
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "e.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump({"items": list(comps)}, f)
        return run("previews.py", "still-time", p, "--comp", comps[0]["name"]).stdout


@needs_ffmpeg
def test_queue_export_and_auto_write_the_still(tmp_path, kk):
    d = item(kk)
    c = comp("LIB_UI-001_X", lay("CTRL", prop("ADBE Position", (0, [0, 0]), (1, [0, 9]), (2, [0, 9]), (2.5, [0, 999]))), dur=3.0)
    e = tmp_path / "e.json"
    e.write_text(json.dumps({"items": [c]}), encoding="utf-8")
    out = run("previews.py", "queue", "UI-001", "--home", kk, "--export", e).stdout
    assert "KEYS\tUI-001\t1 animated, finished at" in out
    calls = [json.loads(x) for x in out.splitlines() if x.startswith("{")]
    assert len(calls) == 2 and "/s/s.png" in calls[1]["outPath"] and len(calls[1]["times"]) == 2
    root = next(x.split("\t")[1] for x in out.splitlines() if x.startswith("RUN"))
    assert "frames for the still" in run("previews.py", "auto", root).stdout
    for i, b in enumerate([(0, 0, 2, 2), (100, 50, 120, 60)]):              # after the slide-out: almost empty
        os.makedirs(os.path.join(root, "UI-001", "s"), exist_ok=True)
        picture(os.path.join(root, "UI-001", "s", f"s_{i}.png"), "320x180", box=b)
    out = run("previews.py", "auto", root).stdout
    assert "STILL\tUI-001\t128x68" in out and "(keys-" in out
    m = meta_of(d)
    assert m["still"] == "still.png" and m["still_size"] == [128, 68] and m["still_box"] == [96, 46, 224, 114]
    assert 1.0 <= m["still_time"] < 2.0 and previews.png_size(str(d / "still.png")) == (128, 68)


@needs_ffmpeg
def test_auto_without_export_uses_the_measured_frame(tmp_path, kk):
    d = item(kk)
    out = run("previews.py", "queue", "UI-001", "--home", kk, "--probes", 3).stdout
    root = next(x.split("\t")[1] for x in out.splitlines() if x.startswith("RUN"))
    for i in range(3):
        os.makedirs(os.path.join(root, "UI-001", "p"), exist_ok=True)
        picture(os.path.join(root, "UI-001", "p", f"p_{i}.png"), "320x180", box=(10, 10, 60, 40))
    assert "(static)" in run("previews.py", "auto", root).stdout
    assert meta_of(d)["still_basis"] == "static" and meta_of(d)["preview"] == "preview.png"


@needs_ffmpeg
def test_still_by_hand_and_save_check_todo(tmp_path, kk):
    d = item(kk)
    f = picture(tmp_path / "f.png", "320x180", box=(10, 10, 60, 40))
    src, work = tmp_path / "p.aep", tmp_path / "w.aep"
    src.write_bytes(b"aep")
    run("keremkit.py", "--home", kk, "save-prep", src, work, "--items", d)
    (d / "item.aep").write_bytes(b"x")
    out = run("keremkit.py", "--home", kk, "save-check", work, "--items", d / "item.aep").stdout
    assert "TODO\tstill.png" in out
    assert "OK\tUI-001\tstill.png 68x48" in run("previews.py", "still", "UI-001", f, "--home", kk).stdout
    out = run("keremkit.py", "--home", kk, "save-check", work, "--items", d / "item.aep").stdout
    assert "still.png" not in out
    empty = picture(tmp_path / "e.png", "320x180", box=(0, 0, 1, 1), color="black@0.0")
    assert run("previews.py", "still", "UI-001", empty, "--home", kk, check=False).returncode != 0


# ------------------------------------------------------------------ LOOK gate and template line
@pytest.mark.parametrize("text,kind", [
    ("ekran görüntüsü al ve bak", "look"), ("bitince karelere bak", "look"), ("take a look at the result", "look"),
    ("kafana göre takıl", "free"), ("bu sahnede doğaçlama git", "free"), ("serbestsin", "free"),
    ("ekran görüntüsü alma", None), ("görsellere bakma", None), ("ekran görüntüsü almadan ilerle", None),
    ("kafana göre takılma", None), ("doğaçlama yapma", None), ("do not take screenshots", None),
    ("kullanıcı istemedikçe ss alıp bakmak yasak", None), ("bana soru sorma, hepsini hallet", None),
    ("sayacı ekle ve kontrol et", None), ("", None), (None, None)])
def test_look_permission(text, kind):
    got = keremkit.look_permission(text)
    assert (got[0] if got else None) == kind


def test_preflight_look_template_and_golden6(kk):
    def pf(task, text):
        return run("keremkit.py", "--home", kk, "preflight", task, "--request", text).stdout
    out = pf("preview", "yeni video için önizleme yap")
    assert "LOOK forbidden" in out and "TEMPLATE the HTML preview" in out and "GOLDEN 6" in out and "verify" in out
    assert 'LOOK allowed for this job only - the user\'s words: "kafana göre takıl"' in pf("ae-build", "kafana göre takıl")
    assert "TEMPLATE" not in pf("ae-build", "logo ekle") and "TEMPLATE" in pf("ae-build", "html hazırla")
    set_prefs(kk, verification={"screenshots": "free"})
    assert "LOOK allowed (verification.screenshots=free)" in pf("ae-build", "logo ekle")


# ------------------------------------------------------------------ postcheck: placeholders and AI look
def shape(name, kinds=("Rect",), paint=("Fill",), size=(90, 90), rnd=10, y=0, **kw):
    L = layer(name)
    L.update(type="ShapeLayer", label=2, inPoint=0, outPoint=5, contentsGroup={"groups": [{"matchName": "ADBE Vector Group", "groups": [
        {"matchName": "ADBE Vectors Group", "groups":
            [{"matchName": f"ADBE Vector Shape - {k}", "properties": [
                {"matchName": "ADBE Vector Rect Size", "value": list(size)},
                {"matchName": "ADBE Vector Rect Roundness", "value": rnd}]} for k in kinds]
            + [{"matchName": f"ADBE Vector Graphic - {p}"} for p in paint]}]}]})
    L["transformGroup"] = {"properties": [{"matchName": "ADBE Position", "value": [960, y, 0]}]}
    L.update(kw)
    return L


def text(name, s, y):
    L = layer(name)
    L.update(type="TextLayer", label=2, text=s, inPoint=0, outPoint=5,
             transformGroup={"properties": [{"matchName": "ADBE Position", "value": [960, y, 0]}]})
    return L


def main_comp(*layers):
    return [{"id": 1, "name": "MAIN", "type": "CompItem", "frameRate": 60, "width": 1920, "height": 1080, "layers": list(layers)}]


def test_placeholder_shapes_fail(kk, tmp_path):
    c = main_comp(shape("ICN_Premiere"), shape("SHP_Card"), shape("ICN_Plate"), shape("NULL_Logo"),
                  shape("AppLogo", kinds=("Ellipse",)), shape("ICN_Drawn", kinds=("Rect", "Group")),
                  shape("ICN_Grad", paint=("G-Fill",)))
    out = run("qc.py", "ae-postcheck", export(tmp_path, c), "--home", kk, check=False).stdout
    hit = [x for x in out.splitlines() if "PLACEHOLDER_SHAPE" in x]
    assert len(hit) == 2 and "ICN_Premiere" in hit[0] and "AppLogo" in hit[1]


@needs_ffmpeg
def test_flat_pictures(tmp_path):
    import qc
    assert qc.flat_picture(str(picture(tmp_path / "a.png", "200x200", box=(50, 50, 100, 100))))
    disc = tmp_path / "disc.png"
    ff("-f", "lavfi", "-i", "color=c=0x202020:s=300x300:d=0.1", "-f", "lavfi", "-i", "color=c=purple:s=140x140:d=0.1",
       "-filter_complex", "[0][1]overlay=80:80", "-frames:v", "1", disc)
    assert qc.flat_picture(str(disc))
    real = tmp_path / "real.png"
    ff("-f", "lavfi", "-i", "testsrc=s=300x300:d=0.1", "-frames:v", "1", real)
    assert not qc.flat_picture(str(real))


def test_ai_look_warns_and_can_be_off(kk, tmp_path):
    c = main_comp(text("TXT_A", "Hepsi bir arada — simdi", 300), text("TXT_B", "Baslik", 400), text("TXT_C", "Alt", 500),
                  shape("UI_Btn", size=(300, 80), rnd=40, y=650), text("TXT_D", "2024–2025", 900))
    p = export(tmp_path, c)
    out = run("qc.py", "ae-postcheck", p, "--home", kk).stdout
    assert "WARN AI_GLYPH MAIN / TXT_A" in out and "TXT_D" not in out and "WARN AI_LAYOUT MAIN" in out
    set_prefs(kk, design={"ai_check": "off"})
    assert "AI_" not in run("qc.py", "ae-postcheck", p, "--home", kk).stdout


# ------------------------------------------------------------------ audio-only cut, merge-wordless, accept
@needs_ffmpeg
def test_audio_only_cut(tmp_path):
    wav, out = tmp_path / "a.wav", tmp_path / "c.json"
    ff("-f", "lavfi", "-i", "aevalsrc='if(between(t,1,2)+between(t,4,5),0.5*sin(880*t),0)':d=6:s=16000", wav)
    res = run("cutlist.py", "build", "--media", wav, "--audio-only", "--rel-db", -10, "--noise-db", -40, "-o", out).stdout
    segs = json.loads(out.read_text(encoding="utf-8"))["segments"]
    assert "audio only" in res and len(segs) == 2
    assert segs[0]["src_in"] < 1.0 < segs[0]["src_out"] < 2.6 and 3.4 < segs[1]["src_in"] < 4.0 + 0.1
    assert run("cutlist.py", "build", "--media", wav, "-o", out, check=False).returncode != 0


def test_merge_wordless(tmp_path):
    w, sp, out = tmp_path / "w.json", tmp_path / "s.json", tmp_path / "o.json"
    w.write_text(json.dumps({"segments": [{"start": 0, "words": [{"word": "a", "start": 0, "end": 1}]},
                                          {"start": 9, "words": [{"word": "z", "start": 9, "end": 10}]}]}), encoding="utf-8")
    sp.write_text(json.dumps({"spans": [
        {"id": 1, "start": 5.0, "end": 6.0, "offset": 4.9, "words": [{"word": "m", "start": 0.2, "end": 0.6}]},
        {"id": 2, "start": 7.0, "end": 8.0, "offset": 6.9, "words": None}]}), encoding="utf-8")
    res = run("transcript.py", "merge-wordless", w, sp, "-o", out).stdout
    segs = json.loads(out.read_text(encoding="utf-8"))["segments"]
    assert "OK added=1 words from 1 of 2 spans" in res
    assert [x["words"][0]["word"] for x in segs] == ["a", "m", "z"] and segs[1]["words"][0]["start"] == 5.1
    assert "added=0" in run("transcript.py", "merge-wordless", out, sp, "-o", out).stdout      # twice = no doubles
    sp.write_text(json.dumps({"spans": [{"id": 1, "start": 5.0, "end": 6.0, "offset": 4.9, "words": [
        {"word": "m", "start": 5.2, "end": 5.6}]}]}), encoding="utf-8")
    assert "absolute" in run("transcript.py", "merge-wordless", w, sp, "-o", out, check=False).stderr


def test_accept_prints_what_it_changes(tmp_path):
    f = tmp_path / "r.json"
    f.write_text(json.dumps({"removals": [{"id": 1, "src_in": 1, "src_out": 2, "removed": "bu bu", "apply": False},
                                          {"id": 2, "src_in": 3, "src_out": 4, "removed": "ki", "apply": True}]}), encoding="utf-8")
    out = run("transcript.py", "accept", f, "--ids", "1,7", "--reject", "2").stdout
    assert 'ACCEPT\t1\t' in out and '"bu bu"' in out and "REJECT\t2" in out and "WARN\tid 7" in out and "OK apply=1 of 2" in out

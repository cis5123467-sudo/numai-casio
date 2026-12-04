#!/usr/bin/env python3
"""Exercise the new v0.1.4 menu shortcuts, organic diagrams and summary equation links in the G3A."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import subprocess

from PIL import Image

root = Path(__file__).resolve().parents[1]
output = root / "verification/v0.1.4-r10"
emulator = os.environ.get("CASIO_EMULATOR", "/tmp/numplay-toolchain/emu-build/emucasiocalc")
addin = root / "release/numai-casio-v0.1.4-r10.g3a"


def run(name, keys):
    folder = output / name
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.png"):
        old.unlink()
    script = ", ".join(("scale 1", "wait 0.7s", *keys, "MENU"))
    result = subprocess.run([emulator, "--headless", "--model", "cg50", "--keys", script, addin],
                            cwd=folder, capture_output=True, text=True, timeout=90)
    log = result.stdout + result.stderr
    (folder / "run.log").write_text(log)
    assert result.returncode == 0 and "add-in exited after" in log and "stopped with an error" not in log, log
    return folder


def screen(folder, name):
    with Image.open(folder / (name + ".png")) as image:
        assert image.size == (396, 224)
        return image.convert("RGB")


def family(item):
    number, count = item
    keys = ["OPTN", "4", str(number)]
    for row in range(1, count + 1):
        keys.extend((str(row), "wait 0.35s", f"shot formula-{row}.png",
                     "EXE", "wait 0.55s", f"shot topic-{row}.png", "EXIT", "EXIT"))
    folder = run(f"organic-{number}", keys)
    diagrams = set()
    for row in range(1, count + 1):
        diagram = screen(folder, f"formula-{row}").crop((5, 48, 391, 148))
        # A structure has bond/atom pixels in this area and white margins.
        assert len(diagram.getcolors()) > 1
        assert diagram.getpixel((0, 0)) == (255, 255, 255)
        assert screen(folder, f"topic-{row}").tobytes() != screen(folder, f"formula-{row}").tobytes()
        diagrams.add(diagram.tobytes())
    assert len(diagrams) == count


def reactions(item):
    number, stages_by_row = item
    keys = ["OPTN", "4", *(["DOWN"] * (number - 1)), "EXE"]
    for row, stages in enumerate(stages_by_row, 1):
        keys.extend((str(row), "wait 0.25s", f"shot equation-{row}-0.png"))
        for stage in range(1, stages + 1):
            keys.extend(("RIGHT", "wait 0.25s", f"shot equation-{row}-{stage}.png"))
        keys.extend(("RIGHT", "wait 0.25s", f"shot equation-{row}-end.png", "EXIT"))
    folder = run(f"reactions-{number}", keys)
    for row, stages in enumerate(stages_by_row, 1):
        frames = [screen(folder, f"equation-{row}-{stage}") for stage in range(stages + 1)]
        # Each stage has different content below the step counter.
        assert all(a.crop((0, 23, 396, 210)).tobytes() != b.crop((0, 23, 396, 210)).tobytes()
                   for a, b in zip(frames, frames[1:])), (number, row)
        assert frames[-1].tobytes() == screen(folder, f"equation-{row}-end").tobytes(), (number, row)


def topic_examples():
    folder = run("course-examples", ["OPTN", "4", "6", "1", "EXE", "DOWN", "DOWN",
                                    "wait 0.45s", "shot note.png", "EXE", "wait 0.35s",
                                    "shot examples.png", "1", "wait 0.35s", "shot structure.png",
                                    "EXE", "wait 0.45s", "shot returned.png"])
    note = screen(folder, "note").tobytes()
    assert note == screen(folder, "returned").tobytes()
    assert len({note, screen(folder, "examples").tobytes(), screen(folder, "structure").tobytes()}) == 3


def shortcuts():
    folder = run("menus", ["SHIFT", "EXE", "1", "wait 0.35s", "shot courses.png",
                           "EXIT", "OPTN", "2", "wait 0.35s", "shot physics.png",
                           "ALPHA", "XOT", "wait 0.35s", "shot alpha-a.png",
                           "EXIT", "0", "wait 0.35s", "shot second-group.png",
                           "1", "wait 0.35s", "shot group-entry.png"])
    gold = screen(folder, "courses").getpixel((5, 5))
    assert gold[0] > 240 and gold[1] > 190 and gold[2] < 25, gold
    assert len({screen(folder, name).tobytes() for name in
                ("courses", "physics", "alpha-a", "second-group", "group-entry")}) == 5


def summary_links():
    for name, course, chapter, first_equation in (
        ("biology-cell-biology", 7, 1, ()),
        ("chemistry-chemical-changes", 8, 4, ("1",)),
        ("physics-electricity", 6, 2, ("1",)),
    ):
        keys = ["SHIFT", "EXE", "1", str(course), str(chapter), "1",
                "wait 0.4s", "shot summary.png", "DOWN", "DOWN", "wait 0.4s",
                "shot scrolled.png", "OPTN", "wait 0.4s", "shot links.png",
                *first_equation, "wait 0.4s", "shot fact.png", "EXIT", "wait 0.4s",
                "shot returned.png"]
        folder = run(name, keys)
        assert screen(folder, "summary").tobytes() != screen(folder, "scrolled").tobytes(), name
        assert screen(folder, "scrolled").tobytes() == screen(folder, "returned").tobytes(), name
        assert screen(folder, "fact").tobytes() != screen(folder, "returned").tobytes(), name
        assert (screen(folder, "links").tobytes() != screen(folder, "fact").tobytes()) == bool(first_equation), name


def maths_tools():
    folder = run("a-level-toolbox", ["OPTN", "RIGHT", "RIGHT", "wait 0.35s",
                                    "shot cas-page-three.png", "DOWN", "DOWN", "EXE",
                                    "wait 0.35s", "shot toolbox.png", "6", "1", "wait 0.35s",
                                    "shot template.png", "EXE", "wait 0.35s", "shot binomial.png",
                                    "AC", "2", "DIV", "wait 0.35s", "shot denominator.png"])
    assert len({screen(folder, name).tobytes() for name in
                ("cas-page-three", "toolbox", "template", "binomial", "denominator")}) == 5
    save = (folder / "storage/fls0/numai.sav").read_bytes()
    assert b"binom(12,3,0.2)" in save and b"0.23622" in save
    draft = screen(folder, "denominator").crop((8, 175, 75, 223))
    assert (255, 239, 206) in [colour for _, colour in draft.getcolors()]
    folder = run("pascal", ["OPTN", "RIGHT", "RIGHT", "DOWN", "EXE", "6", "6",
                            "DOWN", "6", "6", "EXE", "wait 0.35s", "shot row-66.png",
                            "RIGHT", "RIGHT", "wait 0.35s", "shot panned.png",
                            "EXIT", "wait 0.35s", "shot bounds.png"])
    assert len({screen(folder, name).tobytes() for name in ("row-66", "panned", "bounds")}) == 3


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=3) as pool:
        shortcuts_result = pool.submit(shortcuts)
        links_result = pool.submit(summary_links)
        topic_result = pool.submit(topic_examples)
        maths_result = pool.submit(maths_tools)
        list(pool.map(family, enumerate((5, 5, 7, 4, 8, 5, 5), 1)))
        list(pool.map(reactions, enumerate(([4] * 8, [4, 4, 4, 3, 3, 3], [2, 2], [7, 4]), 8)))
        shortcuts_result.result()
        links_result.result()
        topic_result.result()
        maths_result.result()
    print("All 39 molecule diagrams, 18 equations and 68 reaction steps passed. Topic examples, Key Ideas links, paged menus, Calculator Toolbox and Pascal’s Triangle passed.")

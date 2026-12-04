#!/usr/bin/env python3
"""Build NumAI 0.1.4-r10 for Graph Math+ with the installed fxSDK/gint toolchain."""
from pathlib import Path
import os
import subprocess
import sys
from PIL import Image, ImageDraw, ImageOps

root = Path(__file__).resolve().parents[1]
sdk = Path(os.environ.get("CASIO_SDK", "/tmp/numplay-toolchain/prefix"))
environment = {**os.environ, "PATH": str(sdk / "bin") + os.pathsep + os.environ["PATH"]}
def run(args):
    return subprocess.check_output(list(map(str, args)), cwd=root, env=environment, text=True).strip()
run([sys.executable, root / "tools/check_content_parity.py"])
include = Path(run(["fxsdk", "path", "include"]))
library = Path(run(["fxsdk", "path", "lib"]))
build = root / "build"
build.mkdir(exist_ok=True)
# Derive a larger antialiased maths font from the add-in's existing bitmap.
def calculation_font(sheet):
    glyphs = []
    for code in range(32, 130):
        canvas = Image.new("L", (9, 18))
        draw = ImageDraw.Draw(canvas)
        if code == ord("+"):
            draw.line((1, 9, 7, 9), fill=255)
            draw.line((4, 6, 4, 12), fill=255)
        elif code == 127:
            draw.line((1, 6, 7, 6), fill=255, width=2)
            draw.line((2, 7, 2, 13), fill=255)
            draw.line((6, 7, 6, 13), fill=255)
        elif code == 128:
            draw.line((2, 6, 6, 12), fill=255)
            draw.line((6, 6, 2, 12), fill=255)
        elif code == 129:
            for y in (7, 10):
                draw.line(((1, y + 1), (3, y), (5, y + 1), (7, y)), fill=255)
        else:
            x, y = (code % 16) * 7 + 1, (code // 16) * 9 + 1
            glyph = ImageOps.invert(sheet.crop((x, y, x + 5, y + 7)))
            canvas.paste(glyph.resize((8, 14), Image.Resampling.BILINEAR), (0, 2))
        pixels = canvas.tobytes()
        packed = [(pixels[i] & 0xf0) | (pixels[i + 1] >> 4) for i in range(0, len(pixels), 2)]
        glyphs.append("    {" + ", ".join(map(str, packed)) + "},")
    return "static const uint8_t calculation_font[98][81] = {\n" + "\n".join(glyphs) + "\n};\n"


sheet = Image.open(root / "assets/font5x7.png").convert("L")
(build / "calculation_font.inc").write_text(calculation_font(sheet))
small = build / "casio-font.o"
run([sys.executable, sdk / "bin/fxconv", "-f", root / "assets/font5x7.png", "-o", small,
     "--cg", "--toolchain=sh-elf", "name:casio_small_font", "charset:ascii", "grid.size:5x7",
     "grid.padding:1", "grid.border:0", "line-distance:8"])
objects = [small]
for source in sorted((root / "src").glob("*.c")):
    output = build / (source.stem + ".o")
    run(["sh-elf-gcc", "-m4-nofpu", "-mb", "-nostdlib", "-fno-builtin", "-Os", "-std=gnu11",
         "-fdata-sections", "-ffunction-sections", "-fno-common", "-Wall", "-Wextra",
         "-DFXCG50", "-DPLATFORM_DEVICE=1", '-DNUMAI_VERSION="0.1.4-r10"',
         '-DNUMAI_FXCG100=' + ('1' if os.environ.get('NUMAI_MODEL') == 'fxcg100' else '0'),
         "-isystem", include, "-I", root / "src", "-I", build, "-c", source, "-o", output])
    objects.append(output)
elf = build / "NumAI.elf"
run(["sh-elf-gcc", "-m4-nofpu", "-mb", "-nostdlib", "-L", library, "-T", library / "fxcg50.ld",
     "-Wl,--gc-sections,-Map," + str(build / "NumAI.map"), *objects,
     "-Wl,--start-group", "-lgint-cg", "-lc", "-lopenlibm", "-lgcc", "-Wl,--end-group", "-o", elf])
raw = build / "NumAI.bin"
run(["sh-elf-objcopy", "-O", "binary", elf, raw])
logo = Image.open(root / "src/icon.png").convert("RGBA")
logo.thumbnail((40, 40), Image.Resampling.LANCZOS)
for selected, colour in [(False, "#ffffff"), (True, "#ffb52b")]:
    icon = Image.new("RGBA", (92, 64), colour)
    icon.alpha_composite(logo, ((92-logo.width)//2, (44-logo.height)//2))
    icon.convert("RGB").save(build / ("selected.png" if selected else "icon.png"))
(root / "release").mkdir(exist_ok=True)
release = root / "release/numai-casio-v0.1.4-r10.g3a"
run(["fxgxa", "--g3a", "--name=NumAI", "--internal=@NUMAI", "--version=00.01.0410",
     "--icon-uns=" + str(build / "icon.png"), "--icon-sel=" + str(build / "selected.png"),
     "-o", release, raw])
print(f"{release} — {release.stat().st_size:,} bytes")

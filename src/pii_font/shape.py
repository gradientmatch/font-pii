"""Runs hb-shape and reports which characters the font detected."""
import re
import subprocess
import tempfile

_INTERMEDIATE = re.compile(r"\.(c|a|b|e|h|k|m|x|s[0-9]|nm|ni|nn|v|w|hn|hm|hw)$|^(nc|dc)\.")


def is_detected(glyph: str) -> bool:
    return glyph.endswith(".T") or glyph == "block"


def shape_glyphs(lines, font, shaper="ot", features=None) -> list[list[str]]:
    """Glyph names for every line, from one hb-shape call.

    Raises ValueError if a line does not give one glyph per character, or if an
    intermediate glyph is left in the output.
    """
    lines = list(lines)
    if any("\n" in line or "\r" in line for line in lines):
        raise ValueError("a line must not contain a line break")
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".txt") as handle:
        handle.write("".join(line + "\n" for line in lines))
        handle.flush()
        command = [
            "hb-shape",
            f"--shaper={shaper}",
            "--no-positions",
            "--no-clusters",
            f"--text-file={handle.name}",
        ]
        if features:
            command.append(f"--features={features}")
        command.append(str(font))
        result = subprocess.run(
            command, capture_output=True, encoding="utf-8", check=True
        )
    rows = result.stdout.split("\n")[: len(lines)]
    if len(rows) != len(lines):
        raise ValueError(f"{len(lines)} lines in, {len(rows)} lines out: {result.stderr}")
    shaped = []
    for line, row in zip(lines, rows):
        glyphs = row[1:-1].split("|") if row[1:-1] else []
        if len(glyphs) != len(line):
            raise ValueError(f"{len(line)} characters, {len(glyphs)} glyphs: {line!r} {row}")
        left = [g for g in glyphs if _INTERMEDIATE.search(g)]
        if left:
            raise ValueError(f"intermediate glyphs {left} left in {line!r}")
        shaped.append(glyphs)
    return shaped


def font_mask(lines, font, shaper="ot", features=None) -> list[str]:
    return [
        "".join("X" if is_detected(g) else "." for g in glyphs)
        for glyphs in shape_glyphs(lines, font, shaper, features)
    ]

"""This project's font as drawn, as a system of the outside benchmark.

Every line is shaped with HarfBuzz (`hb-shape`) and a character counts as masked when its glyph
is a masking glyph: the detector `pii-font` of `bench/detectors/font.py`. It is English and
US/Canada only; the document language the benchmark passes in is ignored.

`install.sh` links this file into the benchmark's `pbench/systems/`.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(PROJECT), str(PROJECT / "src")]

NOTE = "font as drawn, English and US/Canada only, document language ignored"


def _output(*command: str) -> str:
    return subprocess.run(command, capture_output=True, text=True, check=True, cwd=PROJECT).stdout.strip()


def git_state() -> dict:
    """The project's commit, and whether tracked or new files differ from it."""
    return {"commit": _output("git", "rev-parse", "HEAD"),
            "uncommitted_changes": bool(_output("git", "status", "--porcelain"))}


class System:
    supports_payload = False

    def setup(self) -> None:
        from bench import detectors

        self.detector = detectors.make("pii-font")
        # The whole run uses one private copy of the font, so a rebuild during the run cannot
        # mix two fonts, and the recorded sha256 is that of the file that was used.
        self.folder = Path(tempfile.mkdtemp(prefix="pii-font-bench-"))
        source = self.detector.font
        self.font = self.folder / source.name
        shutil.copyfile(source, self.font)
        self.detector.font = self.font
        # The detector's kind of a range comes from the Python reference, which is extra work
        # the font does not do and would be counted in the latency. Scoring ignores labels.
        self.detector._kind = lambda *args: "detail"

    def detect(self, text: str, lang: str):
        return [(start, end, "masked") for start, end, _ in self.detector.predict([text])[0]]

    def teardown(self) -> None:
        shutil.rmtree(self.folder, ignore_errors=True)

    def info(self) -> dict:
        data = self.font.read_bytes()
        return {
            "note": NOTE,
            "font": {"file": "build/PIIMono.ttf", "size_bytes": len(data),
                     "sha256": hashlib.sha256(data).hexdigest()},
            "project": git_state(),
            "versions": {"harfbuzz": _output("hb-shape", "--version").split("\n")[0]},
            "load_average_at_start": [round(x, 1) for x in os.getloadavg()],
            "latency_includes": "one hb-shape process started per document",
        }

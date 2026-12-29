"""This project's plain Python reference detector as a system of the outside benchmark.

It reads each line as the font is meant to, without the font: the detector `pii-font-reference`
of `bench/detectors/ours.py`. It is here next to the font as drawn, which is the one that counts.
English and US/Canada only; the document language the benchmark passes in is ignored.

`install.sh` links this file into the benchmark's `pbench/systems/`.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(PROJECT), str(PROJECT / "src")]


class System:
    supports_payload = False

    def setup(self) -> None:
        from bench import detectors

        self.detector = detectors.make("pii-font-reference")

    def detect(self, text: str, lang: str):
        return [(start, end, "masked") for start, end, _ in self.detector.predict([text])[0]]

    def info(self) -> dict:
        from pbench.systems.pii_font import git_state

        return {
            "note": "Python reference, English and US/Canada only, document language ignored",
            "source_version": self.detector.describe()["version"],
            "project": git_state(),
            "load_average_at_start": [round(x, 1) for x in os.getloadavg()],
        }

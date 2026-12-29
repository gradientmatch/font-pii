"""The detectors the benchmark knows.

A detector has `name`, `describe()` and `predict(texts)`, which gives for every document the
(start, end, kind) ranges it would hide. One with a `load()` has it called before it is timed.
Making a detector raises MissingData when its libraries or files are not there.
"""
from functools import partial

from bench.detectors import cobuildx, gliner
from bench.detectors.fastino import Fastino
from bench.detectors.font import cloaked_sans_pii, pii_font
from bench.detectors.ours import Reference
from bench.detectors.presidio import (presidio, presidio_canpii, presidio_canpii_core,
                                     presidio_core)
from bench.detectors.privacy_filter import PrivacyFilter
from bench.detectors.tracer import Tracer

DETECTORS = {
    "pii-font-reference": Reference,
    "pii-font": pii_font,
    "cloaked-sans-pii": cloaked_sans_pii,
    "pii-font@80": lambda: pii_font(80),
    "cloaked-sans-pii@80": lambda: cloaked_sans_pii(80),
    "presidio": presidio,
    "presidio-core": presidio_core,
    "presidio-canpii": presidio_canpii,
    "presidio-canpii-core": presidio_canpii_core,
    **{entry[0]: partial(gliner.Gliner, *entry) for entry in gliner.DETECTORS},
    "tracer": partial(Tracer, "tracer"),
    "tracer-core": partial(Tracer, "tracer-core", True),
    **cobuildx.DETECTORS,
    "privacy-filter": partial(PrivacyFilter, "privacy-filter"),
    "privacy-filter-core": partial(PrivacyFilter, "privacy-filter-core", True),
    "gliner2-fastino": partial(Fastino, "gliner2-fastino"),
    "gliner2-fastino-core": partial(Fastino, "gliner2-fastino-core", True),
}


def make(name: str):
    """The detector of that name; MissingData if its files are not there."""
    return DETECTORS[name]()

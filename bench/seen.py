"""What is known about which tool saw which set in training."""

_OURS = ("pii-font-reference", "pii-font", "pii-font@80")
# The training code refuses test splits, but scores on these test parts were read between
# versions of the model, which is a weaker kind of seeing and is said as such.
_OURS_NOTE = ("not trained on this test part; its makers read scores on it while choosing "
              "between versions")
# On these two, a few of the wrong marks of one version were read as well (2026-12-25).
_OURS_READ = ("docs-gretel", "docs-nemotron-us")
_OURS_READ_NOTE = ("not trained on this test part; its makers read scores on it, and a few of "
                   "its wrong marks, while choosing between versions")
# Written after the model. Its people carry names from the public name lists the model was
# trained with; the rules for details are tuned on its development half only.
_FRESH = {
    "formats-us-ca": "never saw this half; tuned on the development half; trained with the "
                     "public name lists its people are drawn from",
    "formats-us-ca-dev": "tuned on this half",
}
# Added after the model and not used in making it. Their scores were known when the name model
# was retrained on legal and business text (2026-12-26), so they are no longer "never seen".
_LATER = ("forms-hyperbots", "mixed-openpii-en", "formats-canpii",
          "mixed-pretendata", "lookalikes-pretendata")
# RedactionBench, added after the model: its scores were read, and for the technical part also
# the shapes of the wrong marks. The whole set holds both.
_SCORES_READ = "not used in training or tuning; its makers read its scores"
_SHAPES_READ = (_SCORES_READ + " and the shapes, not the text, of its wrong marks, which led to "
                "one rule (`pam_`)")
# The business part, since 2026-12-28: counts of what loses score there, by the kind of rule and
# by shape, were read as well, and three rules were built because of them. That is tuning.
_BUSINESS_RULES = "three rules (toll-free numbers, the last four digits, card expiry)"
_BUSINESS_READ = ("not used in training; its makers read its scores, and counts of its misses "
                  "and wrong marks by kind of rule and by shape, never their text, and built "
                  f"{_BUSINESS_RULES} because of those counts")
_WHOLE_READ = ("not used in training; its makers read its scores, the shapes, not the text, of "
               "the wrong marks of its technical part, which led to one rule (`pam_`), and "
               "counts of the misses and wrong marks of its business part by kind of rule and "
               f"by shape, which led to {_BUSINESS_RULES}")
# The e-mail sets: the development part of the same collections was read, and the fixed steps
# for e-mail headers were written from it.
_ENRON_READ = (_SCORES_READ + ", read the development part of the same collections item by "
               "item and wrote the font's rules for e-mail headers from it")
_ENRON_DEV = ("its makers read this part item by item and wrote the font's rules for e-mail "
              "headers from it; not used in training")
# The court judgments (TAB): the name model is trained on four fifths of the training part.
_TAB_READ = ("trained on four fifths of the training part of the same collection, not on this "
             "test part; its makers read the development fifth of the training part item by item, "
             "and read scores on this test part, here and in another benchmark")
_TAB_DEV = "never trained on; its makers read this part item by item"
_READ_OF = {"docs-redactionbench-business": _BUSINESS_READ, "tech-redactionbench": _SHAPES_READ,
            "docs-redactionbench": _WHOLE_READ, "emails-enron": _ENRON_READ,
            "emails-enron-dev": _ENRON_DEV, "court-tab": _TAB_READ,
            "court-tab-dev": _TAB_DEV}
_SMALL = ("gliner-pii-small", "gliner-pii-small-core")
_PRESIDIO = ("presidio", "presidio-core", "presidio-canpii", "presidio-canpii-core")
_KNOWN = {
    ("gliner-nvidia", "docs-nemotron-us"): "trained on this corpus",
    ("gliner-nvidia-core", "docs-nemotron-us"): "trained on this corpus",
    **{(d, "support-presidio"): "its makers' own evaluation set" for d in _PRESIDIO},
    **{(d, "formats-canpii"): "its makers wrote this set"
       for d in ("presidio-canpii", "presidio-canpii-core")},
    **{(d, s): "not known; its makers wrote the templates of some items"
       for d in _PRESIDIO for s in ("formats-us-ca", "formats-us-ca-dev")},
    **{(d, "formats-us-ca"): "not known; its labels were chosen on the development half"
       for d in _SMALL},
    **{(d, "formats-us-ca-dev"): "not known; its labels were chosen on this half" for d in _SMALL},
}


def note(set_id: str, detectors) -> str:
    """One line on the detectors of a set's table."""
    groups: dict[str, list[str]] = {}
    for detector in detectors:
        known = _OURS_NOTE if detector in _OURS else "not known"
        if detector in _OURS and set_id in _OURS_READ:
            known = _OURS_READ_NOTE
        if detector in _OURS and set_id in _FRESH:
            known = _FRESH[set_id]
        if detector in _OURS and set_id in _LATER:
            known = _SCORES_READ
        if detector in _OURS and set_id in _READ_OF:
            known = _READ_OF[set_id]
        groups.setdefault(_KNOWN.get((detector, set_id), known), []).append(detector)
    said = "; ".join(f"{', '.join(names)}: {what}" for what, names in groups.items())
    return f"Seen in training. {said}."

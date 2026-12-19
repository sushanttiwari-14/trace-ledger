"""Describe today's normalized paths without replaying an import decision."""

from difflib import SequenceMatcher


def compare_paths(earlier, selected):
    """Align calls in order. A replacement need not be a rename."""
    alignment = SequenceMatcher(None, earlier, selected, autojunk=False)
    rows = []
    for tag, i, j, k, end in alignment.get_opcodes():
        if tag == "equal":
            rows.extend(("Shared", call) for call in earlier[i:j])
        else:
            rows.extend(("Earlier", call) for call in earlier[i:j])
            rows.extend(("Selected", call) for call in selected[k:end])
    return rows

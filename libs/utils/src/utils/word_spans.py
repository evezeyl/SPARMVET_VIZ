"""Where a text says a word, as a whole word. One rule for the list of BLUEPRINT that finds old words (`utils.old_words`) and for the page that marks the word in a guide
(`app/shared/safe_markdown.py`, which HOME reads too and which therefore must not import the list).

# @deps
# provides: function:word_spans
# consumes: —
# consumed_by: libs/utils/src/utils/old_words.py, app/shared/safe_markdown.py
# doc: .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
from __future__ import annotations

import re
from typing import List, Tuple


def word_spans(text: str, word: str) -> List[Tuple[int, int]]:
    """Where `text` says `word` as a whole word (a number: as a whole number, `90` also in `90.0`), capitals ignored."""
    if re.fullmatch(r"-?\d+(\.\d+)?", word):
        tail = "" if "." in word else r"(?:\.0+)?"
        return [m.span() for m in re.finditer(rf"(?<![\w.]){re.escape(word)}{tail}(?!\w|[.,]\d)", text)]
    return [m.span() for m in re.finditer(rf"(?<!\w){re.escape(word)}(?!\w)", text, re.IGNORECASE)]

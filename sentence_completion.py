"""Grow a text selection outwards to whole sentences.

When "complete sentences" is on, a reader who highlights part of a sentence gets
the surrounding sentences instead. Offsets are UTF-16 code units, matching the
JavaScript string indexes the frontend sends (see ``u16len``/``u16slice`` in
``main.py``). The module is pure: no database, no I/O, easy to unit test.

``expand_to_sentences(text, start, end)`` never crosses the text it is given,
which is always one chapter, so a highlight can never spill into the next chapter.
"""
import re

_TERMINATORS = ".!?\u1362"                            # . ! ? and the Ethiopic full stop
_CLOSERS = "\"')]}\u00bb\u201d\u2019\u300d\u300f"     # quotes/brackets that may trail a sentence
_SPACES = " \t\u00a0\u2009"
_BREAKS = "\r\n"

# Dotted abbreviations. Stored lower-case and without a trailing dot; multi-part
# ones ("i.e", "e.g") are also caught by _INITIALS_RE below.
_ABBREVIATIONS = {
    "mr", "mrs", "ms", "dr", "prof", "sr", "jr", "st", "fig", "figs", "eq",
    "vol", "vs", "etc", "al", "inc", "ltd", "corp", "dept", "approx", "cf",
    "viz", "eg", "ie", "et al", "jan", "feb", "mar", "apr", "jun", "jul",
    "aug", "sep", "sept", "oct", "nov", "dec", "pp", "p",
}
_INITIALS_RE = re.compile(r"(?:[A-Za-z]\.)+[A-Za-z]?")


def _to_units(text):
    """Text as a list with one entry per UTF-16 code unit.

    Astral characters (emoji, some CJK) become the two surrogate code units
    JavaScript sees, so list indexes equal UTF-16 offsets.
    """
    units = []
    for ch in text:
        cp = ord(ch)
        if cp > 0xFFFF:
            cp -= 0x10000
            units.append(chr(0xD800 + (cp >> 10)))
            units.append(chr(0xDC00 + (cp & 0x3FF)))
        else:
            units.append(ch)
    return units


def _word_before(units, i):
    """The dotted/alphanumeric token ending just before index `i` ("Dr", "i.e")."""
    j, buf = i - 1, []
    while j >= 0 and (units[j].isalnum() or units[j] == "."):
        buf.append(units[j])
        j -= 1
    return "".join(reversed(buf))


def _starts_new_sentence(units, j):
    """True when the text at/after `j` looks like the start of a new sentence.

    Spaces are skipped. End of text, a line break, an opening quote/bracket, a
    digit or a capital letter all count. Case-less scripts (e.g. Ethiopic) count
    too, since their letters are neither upper nor lower case.
    """
    n = len(units)
    while j < n and units[j] in _SPACES:
        j += 1
    if j >= n:
        return True
    c = units[j]
    if c in _BREAKS:
        return True
    if c in _CLOSERS or c in "\"'([{":
        return True
    return c.isupper() or c.isdigit() or (c.isalpha() and not c.islower())


def _dot_is_boundary(units, i):
    """Decide whether the single '.' at `i` ends a sentence.

    Rejects decimals (3.14), dotted abbreviations (Dr., Fig., et al., i.e.) and
    initials (J. R. R.), then requires the dot to be followed by the start of a
    new sentence.
    """
    n = len(units)
    prev = units[i - 1] if i > 0 else ""
    nxt = units[i + 1] if i + 1 < n else ""
    if prev.isdigit() and nxt.isdigit():
        return False
    token = _word_before(units, i)
    if token.lower() in _ABBREVIATIONS:
        return False
    if len(token) == 1 and token.isupper():          # lone initial: "J."
        return False
    if _INITIALS_RE.fullmatch(token):                # "U.S." / "i.e" / "e.g"
        return False
    j = i + 1
    while j < n and units[j] in _CLOSERS:
        j += 1
    return _starts_new_sentence(units, j)


def _sentence_bounds(units):
    """All sentence boundaries in `units`, as (starts, ends).

    `starts` are the first non-space index of every sentence (plus 0); `ends` are
    the index just past a terminator and its trailing quotes/brackets (plus the
    text length). A line break always ends a sentence, which is what makes bullet
    points and headings act as boundaries.
    """
    n = len(units)
    starts, ends = [0], []
    i = 0
    while i < n:
        ch = units[i]
        if ch in _BREAKS:
            ends.append(i)
            j = i
            while j < n and (units[j] in _BREAKS or units[j] in _SPACES):
                j += 1
            starts.append(j)
            i = j
            continue
        if ch == ".":
            k = i
            while k < n and units[k] == ".":
                k += 1
            is_end = _starts_new_sentence(units, k) if k - i >= 2 else _dot_is_boundary(units, i)
            term = k
        elif ch in "!?\u1362":
            term, is_end = i + 1, True
        else:
            i += 1
            continue
        if not is_end:
            i = term
            continue
        p = term
        while p < n and units[p] in _CLOSERS:
            p += 1
        ends.append(p)
        q = p
        while q < n and units[q] in _SPACES:
            q += 1
        starts.append(q)
        i = q
    ends.append(n)
    return starts, ends


def expand_to_sentences(text, start, end):
    """Return (start, end) grown so the selection begins and ends on sentences.

    A mid-sentence start moves back to the previous boundary and a mid-sentence
    end moves forward to the end of its sentence. A selection already on
    boundaries, empty selections and out-of-range offsets are returned unchanged.
    """
    units = _to_units(text)
    n = len(units)
    start = max(0, min(start, n))
    end = max(0, min(end, n))
    if end <= start:
        return start, end
    starts, ends = _sentence_bounds(units)
    ref_start, ref_end = start, end
    while ref_start < n and units[ref_start] in _SPACES:
        ref_start += 1
    while ref_end > 0 and units[ref_end - 1] in _SPACES:
        ref_end -= 1
    left = [b for b in starts if b <= ref_start]
    right = [e for e in ends if e >= ref_end]
    new_start = left[-1] if left else 0
    new_end = right[0] if right else n
    if new_end <= new_start:
        return start, end
    return new_start, new_end

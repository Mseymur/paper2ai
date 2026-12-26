"""Running heads, page numbers and stamps: decided over the whole paper, and nothing leaves without being listed."""
import re
from collections import defaultdict

LABELS = {"header", "footer", "header_image", "footer_image", "number", "seal"}
SIDE = "aside_text"
CAN_REPEAT = {"text", SIDE}   # a repeated heading or caption may be a real one
MARGIN = 0.12            # of the page height, at the top and the bottom
SAME_PLACE = 0.02        # of the page height
OFTEN = 3                # pages with the same line in the same place
SENTENCE = 6             # words: too long for a mere label such as "ORIGINAL ARTICLE" on a title page
SOURCE = re.compile(r"\bdoi\b|\b10\.\d{4,9}/|\bissn\b|\bvol(?:ume)?\b|\bno\.|journal|proceedings|conference"
                    r"|transactions|©|\(c\)|copyright|licen[cs]e|arxiv", re.I)
YEAR = re.compile(r"(?<![\d/.-])(?:19|20)\d\d(?![\d/-])")
WORD = re.compile(r"[^\W\d]{3,}")
STAMP = re.compile(r"downloaded from|by guest on|protected by copyright|authori[sz]ed licensed use"
                   r"|t[ée]l[ée]charg[ée] depuis|descargado de|heruntergeladen von", re.I)


def settle(blocks):
    """The blocks without page furniture, and what was left out: [{"page", "text"}]."""
    titles, is_short = {b.page for b in blocks if b.kind == "doc_title"}, len({b.page for b in blocks}) < OFTEN
    outermost = _outermost(blocks)
    candidates = [_is_candidate(block, outermost) for block in blocks]
    places = defaultdict(list)
    for block, is_candidate in zip(blocks, candidates):
        if is_candidate:
            places[_skeleton(block.text)].append(block)
    kept, left_out, shown = [], [], []
    for block, is_candidate in zip(blocks, candidates):
        if not is_candidate:
            kept.append(block)
            continue
        alike = [b for b in places[_skeleton(block.text)] if _is_same_line(b, block)]
        pages = {b.page for b in alike}
        if _stays(block, block.page in titles, len(pages) == 1 and not is_short) and not any(b in shown for b in alike):
            kept.append(block)
            shown += [block] if len(pages) >= OFTEN else []
        elif block.text:
            left_out.append({"page": block.page, "text": block.text})
    return kept, left_out


def _outermost(blocks):
    """{page: (place of its first block, place of its last)}"""
    places = defaultdict(list)
    for block in blocks:
        if block.kind not in {"page", SIDE}:
            places[block.page].append(block.place)
    return {page: (min(found), max(found)) for page, found in places.items()}


def _is_same_line(one, other):
    """In the same place, with the same words."""
    return one.kind == SIDE or abs(one.place - other.place) < SAME_PLACE


def _is_candidate(block, outermost):
    first, last = outermost.get(block.page, (block.place, block.place))
    beyond = block.place - first if block.place < MARGIN else last - block.place if block.place > 1 - MARGIN else 1
    in_margin = block.kind in CAN_REPEAT and beyond < SAME_PLACE
    return block.kind in LABELS or block.kind == SIDE or in_margin


def _stays(block, is_title_page, is_alone):
    """`is_alone`: no other page of a paper of several has this line, so it is no running head whatever it looks like."""
    words = len(WORD.findall(block.text))
    if block.kind == "text":                              # until it repeats; then its first copy stays
        return not STAMP.search(block.text)
    if block.kind == "number" or not words or STAMP.search(block.text):
        return False
    if block.kind in CAN_REPEAT:
        return True
    if is_title_page and (SOURCE.search(block.text) or (YEAR.search(block.text) and words > 1)):
        return True
    return is_alone and (words >= SENTENCE or not is_title_page)


def _skeleton(value):
    """A running head without what changes from page to page."""
    return re.sub(r"[\W\d_]+", "", value).casefold()

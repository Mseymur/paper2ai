"""What an AI should know before it looks at a figure: what the paper is about, and where the text speaks of the figure."""
import re

from .text import tidy

LABEL = re.compile(r"[^\W\d]+\.?\s*(?:[A-Z]\.?)?\d")     # "Fig. 3", "Table A2", in any language
ABOUT = 1500             # characters of the title and the abstract
MENTIONS = 1200          # characters of the sentences that name the figure
LONG = 300               # characters: the first paragraph of this length stands in for a missing abstract
OWN = 30                 # characters by which the caption itself is known among the sentences
SENTENCES = re.compile(r"(?<=[.!?])\s+(?=[^\W\d_a-z])")


def about(regions, texts):
    """(how sure, the paper's own words on what it is about). Best is an abstract with the title; without an abstract, the
    title and the first long paragraph, mostly the introduction; without a title, that paragraph alone."""
    def written(label):
        return [texts[r.order] for r in regions if r.label == label and texts[r.order]]

    title, abstract = written("doc_title"), written("abstract")
    opening = [value for value in written("text") if len(value) > LONG][:1]
    sure = 3 if abstract else 2 if title and opening else 1 if title or opening else 0
    return sure, "\n".join([*title, *(abstract or opening)])[:ABOUT]


def mentions(pages, caption):
    """The sentences that name the figure of this caption, each with the one after it."""
    if not LABEL.match(caption):
        return ""
    word, number = re.match(r"([^\W\d]+)\W*([\w.]+)", caption).groups()
    name = re.compile(rf"\b{re.escape(word[:3])}\w*\.?\s*{re.escape(number.rstrip('.:'))}(?!\d|\.\d)", re.I)
    found, own = [], tidy(caption)
    for page in pages:
        sentences = SENTENCES.split(tidy(re.sub(r"(?<=[a-z])[-\u00ad] (?=[a-z])", "", " ".join(w.text for w in page.words))))
        for i, sentence in enumerate(sentences):
            is_caption = own.startswith(sentence[:OWN]) or own[:OWN] in sentence
            if name.search(sentence) and not is_caption:
                found += [s for s in sentences[i:i + 2] if s not in found]
    return " ".join(found)[:MENTIONS]

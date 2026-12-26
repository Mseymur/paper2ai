# Plan: how well are scanned pages read, and does a second reader catch the mistakes?

Written on 26 December 2026, before the first page was read. Changes after that stand at the end, with their reason.

**Why.** On a scan the AI types every word and nothing checks it: the program only says "unchecked". This is the largest place where wrong
data can look right.

**Read before.** Agreement between several AIs finds bad transcriptions better than asking an AI to judge them
([Consensus Entropy](https://arxiv.org/html/2504.11101v3)); it does not say how often two AIs share a mistake. AIs also rewrite odd words
into likely ones, older OCR programs never do ([Do VLMs Read or Rewrite?](https://arxiv.org/pdf/2607.21617), Table 5). Many scans carry
the text of such an older program, invisible, in the PDF: a second reader that costs nothing.

**Questions.**
1. How many words and numbers of a scanned page does the app get wrong, leave out or make up?
2. How many of these mistakes does a second reading mark, and how many right words does it mark for nothing?
3. Which second reader is worth it: the same AI again, Haiku, Gemini, or the invisible text in the PDF?

**Pages.**
- *Made scans*, truth known: 48 pages of 48 papers with real text (library and both sets of new papers), drawn with a fixed seed from pages
  with 250 words or more; at least 16 with a table. Drawn as pictures, 24 *light* (200 dpi, grey, tilted up to 0.5 degrees, light noise) and
  24 *poor* (120 dpi, tilted up to 1 degree, blurred, noisy, pale, strong JPEG), put into PDFs without text and converted by the app itself.
- *A real picture-only paper* of 14 pages that the library also holds as a normal PDF: truth known.
- *Real old scans* (1949, 1984, 1986) with invisible text: no truth; every place where the readings differ in a number is looked at by eye.

**Readers.** The app's recommended one (Claude Sonnet 5.6, low); against it the same AI on a slightly different picture, Claude Haiku 5.5 (low),
Gemini Helium (low). No local models (decided 26 December).

**Counting.** Words of both texts without markup, case, punctuation at the edges and hyphens at line ends, lined up in order. A word of the app that the page does not
have is *wrong*; a word of the page that the app lacks is *missing*. Running heads, page numbers and text in figures are left out on both sides.
Numbers are counted apart. A mistake is *caught* when the second reading differs at that place.
All mistakes in numbers and a sample of the others are looked at against the picture before they count.

**What decides.** A second reader goes into the program only if it catches at least two of three mistakes in numbers, and marks at most about
one right number in a hundred. If the app makes almost no mistakes, nothing is built, and that is the result.
The invisible text costs nothing, so it is tried first.

**Limits known before.** Made scans are cleaner than a bad photocopy; truth comes from our own reading of the PDF's text; two of the readers come from one company.


## Changes, 26 December 2026

1. **The checks without an AI came first** (advice of a reviewer): the picture-only paper against its normal twin, the old scans against their invisible text.
2. A third level, *awful* (90 dpi), was added after a trial with 12 pages: on *light* and *poor* scans there was nearly nothing to catch.
   Three levels of 16 pages. The first draw had put most tables on one level and was thrown away.
3. **No second reader is built.** It met the first rule (two of three mistakes) only by marking far too many right numbers. The answer that needed no second reader,
   asking the first one to mark what it is not sure of, was found on these pages. So it was tested again on 64 fresh pages (3 of them had been seen), with a fourth
   level nobody had tuned for (*copy*: only black and white, as from an old copier).
4. Pages with larger formulas or figures were left out, because the words of LaTeX cannot be lined up with the printed signs.

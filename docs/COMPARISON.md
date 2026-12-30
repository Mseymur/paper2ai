# How paper2ai compares with MinerU, Marker and others

Measured between 24 and 29 December 2026. Every number here was either measured by us, and can be measured again with the commands at the end, or
has a link to the page that states it. Where another tool is better, it says so.

## In short

**Three measures, never to be mixed:** (1) *Converting*: what it takes to make the file from the PDF, in price, tokens and time, once for each paper. (2) *Correctness of the file*: whether its text, tables and figures are the same as on the printed page; no question is asked. (3) *Asking*: what a question to an AI about the finished file takes, in tokens, price and time, and whether the answer is right. A right answer does not prove a right file, because an AI may open pictures or see through a mistake.

**Correctness of the file, 29 December, 16 papers, facts compared with the page:** figures 98.7% right in our file, 58.0% in that of MinerU's advanced mode, 38.2% in Marker's and 24.1% in that of MinerU's standard mode. In clean tables all are level (98 to 100%). **Asking, 30 December, 20 papers, one Markdown file alone:** Claude Sonnet answered 94% of 117 questions right from our file, 64% from MinerU's `advanced`, 53% from MarkItDown's, 52% from Marker's and 47% from MinerU's `standard`; Claude Opus 98%, 65%, not asked, 52% and 46%. [All numbers of that day](../evaluation/RESULTS.md).

The other points come from the benchmark of 27 December: 60 new papers, MinerU 4.5.5, Marker 2.2.1, MarkItDown 0.1.10 and the plain PDFs. [All its numbers](../evaluation/BENCHMARK-RESULTS.md).

- **Asking. Everybody gets the text; the difference is everything else** in a paper. With only one file at hand, a small AI answered 75 of 75 questions about tables and figures from ours, 45 from MinerU's, 48 from Marker's, 49 from MarkItDown's and 70 from the PDF. About the text it was 40 or 41 of 41 with every file.
- **Figures, in the file and when asking:** ours describes them in words and numbers. MinerU keeps the pictures beside its file: an AI that can open them finds most answers (32 of 35), one that gets only the file 5 (ours 35).
- **Asking, with a small AI (Claude Haiku):** better than MinerU at the page to cite (91% against 40 to 78%), with one file alone (115 against 86 of 116) and at checking a draft (134 against 126 to 128 of 134), with about 0.6 times the tokens for drafts.
  Copying difficult tables and finding all studies on a topic: no difference shown.
- **Correctness of the file, tables:** 99.4% of ours were right, 82.8% of MinerU's, 56.9% of Marker's, 24.1% of MarkItDown's. Wrong without a warning: 1, 30, 75 and 132 of 174. Two earlier tests with 349 tables show the same order.
  A strict count without an AI shows no lead over MinerU (69.0% and 68.4%).
- **Asking, with the stronger Claude Sonnet:** drafts were checked equally well with ours, MinerU's and the PDFs. Ours took fewer tokens than MinerU's and less time than both.
- **Asking, against the plain PDFs:** no gain in right answers was shown; the small AI named the right page more often (91% against 76%; the strong one 97% with both), and drafts and copied tables took about two thirds of the time.
- **Converting: they are free, and more private.** They use small AI models of their own that run on your computer, so they need no account and send nothing away; ours asks a much larger model and costs $0.57 to $0.80 a paper at list prices, $0.28 to $0.51 in save mode. Marker is also much faster. MinerU reads more kinds of files and languages.
- **They are better at leaving out page headers and footers.**

## Earlier: a public benchmark

118 pages of [olmOCR-bench](https://huggingface.co/datasets/allenai/olmOCR-bench), a test written by Ai2, scored with Ai2's own code. For our
program these pages were new: its code was frozen before the first look, and the first run counts. Repairs made since are not included.
We did develop it on 240 *other* pages of the same benchmark and chose the model on 40 more, so we knew this kind of test. MinerU's and Marker's
makers may know it as well.

| Tests passed | Tables (246 tests, 48 pages) | Reading order in columns (150, 40 pages) | Headers and footers left out (88, 30 pages) |
|---|---|---|---|
| **paper2ai**, Claude Sonnet 5.6 | **89.4%** | 88.0% | 80.7% |
| **paper2ai**, Claude Haiku 5.5 | 89.0% | **90.0%** | 80.7% |
| **MinerU** 4.5.4, `standard` (26 December) | 80.9% | 86.0% | 95.5% |
| **MinerU** 4.4.6, `standard` | 79.7% | 84.0% | **97.7%** |
| **Marker** 2.2.1, `fast` | 69.1% | 76.7% | **97.7%** |
| Our lead over MinerU 4.5.4 (Sonnet) | +8.5 points (0.5 to 17.1) | +2.0 (−1.4 to 6.2): may be chance | −14.8 (−33.7 to −1.2) |
| Our lead over MinerU 4.4.6 (Sonnet) | +9.8 points (2.2 to 18.5) | +4.0 (−0.7 to 9.0): may be chance | −17.0 (−35.7 to −2.7) |
| Our lead over Marker (Sonnet) | +20.3 points (9.6 to 31.4) | +11.3 (5.3 to 17.8) | −17.0 (−36.2 to −2.6) |

In brackets: the 95% interval, from drawing whole pages again, 10,000 times. When spaces, punctuation and capitals are ignored, the
table results are 90.7 (Sonnet), 89.8 (Haiku), 82.9 (MinerU) and 76.4 (Marker), and our lead over MinerU is 7.7 points (0.0 to 16.1).

**Why we lose on headers.** Our 17 failures lie on 8 of the 30 pages, and 10 of them on a single one: the first page of a journal article, where we
keep the journal's name, volume, pages and copyright line. We keep them on purpose, because an AI needs them to cite the paper; the test counts
them as clutter. The other 7 are mostly real clutter, such as "Downloaded from … on July 9, 2017", a photo credit or a form number. There the rivals are better.

*How they do it:* both drop every block that their layout model calls a header or footer. That is simple and scores high here, but real text goes with it when the model is wrong. We start from the same kind of label and keep two sorts of line:
the publication details on a title page, and a longer line that no other page has. Everything left out is listed in `report.json`. *Since then* we repaired title pages: on the same 30 pages today's version passes 76 of 88 (86.4%). We had studied
these pages by then, so the clean score stays 80.7%. Of the 12 left, 9 are on that one title page: journal, volume with pages, issue and copyright line (4), the link to the supplement (2), and clutter we should drop (3: price code, manuscript number, "Printed in U.S.A."). MinerU's and Marker's files of that page name neither the journal's volume nor its pages. Without that page: ours 74 of 77 (96.1%, known pages; 70 of 77 in the clean run), both others 75 of 77 (97.4%).

**Was the test fair to them?** Marker's maker reports [69.0% on tables](https://github.com/datalab-to/marker#olmocr-bench) for the mode we ran, on the whole
benchmark. We measured 69.1% on our part of it. For MinerU 4 we found no published number to compare with.

### Limits of this measurement

- **Neither rival ran at its best.** Marker's `fast` is its default on a Mac. For its larger mode `vllm` its maker reports
  [90.9% on tables](https://github.com/datalab-to/marker#olmocr-bench), about our result; we have not run that. MinerU also has an
  `advanced` tier that we have not run.
- Other open models report 90 to 92% on the tables of the whole benchmark, for example
  [Chandra 2 with 92.1%](https://github.com/datalab-to/chandra/blob/master/docs/benchmarks.md). Those are their makers' numbers on more pages. So we do **not**
  claim to be the best at tables.
- One run each, 118 pages, one computer. A failed test is not always a wrong table: two other AIs judged most of our failures to be right
  in the file. The rivals' failures did not get that second look, except for the cases below.

## Earlier: two tests with 120 new papers

The benchmark is a known test, and its other half helped us to build the program. So we took 60 arXiv papers from 15 fields by a rule written down before
([PLAN-new-papers.md](../evaluation/PLAN-new-papers.md)), froze the program, and compared every tool's tables with the authors' own LaTeX and the printed
page. We repaired what this test showed, froze the program again and repeated everything with 60 other papers. An AI judge that did not know which tool it was looking at compared the
tables by meaning; the tables it called wrong, and a sample of the others, were then looked at by fresh AI agents, also without names, and their verdict counted.

| Right: nothing in the table misleads | First test, 176 tables | Second test, 173 tables | Second test: wrong **without a warning** |
|---|---|---|---|
| **paper2ai**, Claude Sonnet 5.6 | 94.3% | **99.4%** | 1 |
| **paper2ai**, Claude Haiku 5.5 | 93.8% | 97.7% | 3 |
| The PDF given to Claude Sonnet 5.6, one table a question | **98.3%** | **99.4%** | 1 |
| **MinerU** 4.5.4, `standard` (26 December; 150 tables as in 4.4.6, the other 23 judged by the AI alone) | not run | 77.5% | 39 |
| **MinerU** 4.4.6, `standard` | 86.4% | 78.6% | 37 |
| **Marker** 2.2.1, `fast` | 51.1% | 50.3% | 86 |
| **MarkItDown** 0.1.10 | 11.4% | 18.5% | 141 (76 of them: no table at all) |

- **Our lead over MinerU** is 8.0 points in the first test (3.0 to 13.2) and 20.8 in the second (14.3 to 28.2). In the second, 36 tables were right only in ours and none only in MinerU's.
  Over Marker it is 43.2 and 49.1 points.
- **The plain PDF did better than ours in the first test and as well in the second.** It costs a new reading for every table: $17.41 and 8.7 seconds each for 173 tables. A whole paper with all its
  tables, figures and formulas costs $0.57 to $0.80 with us, once ($0.40 on average in our first library).
- **A score without any AI shows no sure lead over MinerU.** It asks whether all numbers of a LaTeX row stand in one row, in order, with nothing else, and gives in the second test
  65.3% of tables for ours, 60.1% for MinerU, 55.5% for Marker and 72.3% for the plain PDF, which is ahead of ours here. It also fails right tables, such as those with a merged cell written out. We looked at all 17
  tables where another tool passed and ours did not: no value was wrong.
- **In the first test five of our wrong tables had been read right by the AI and were spoiled by our own check**, which trusted the PDF's stored text more than
  the picture: a minus sign of a lower bound, a raised minus in a name, bars over letters. That was repaired between the tests. The one wrong table of the second test had lost its bars in the same way;
  this has been repaired since, so the program is now newer than the one tested.
- The judge comes from the same company as our reader. It found 20 of 20 planted digits and gave 19 of 20 copies the same verdict, in both tests. Two faults of the measuring script were found after the scores were
  known and corrected for everybody; the scores before the correction stand in [RESULTS.md](../evaluation/RESULTS.md) and tell the same story.
- All these are arXiv papers, made with LaTeX. Scans and papers from other publishers were not part of this test.

## What went wrong in the others, looked up on the printed page

| Page | Printed | What the tool wrote | Any warning? |
|---|---|---|---|
| Correlations (`2d54e996d1`) | −.34, −.25, −.20 | Marker: .34, .25, .20. Every minus sign is lost, so each relation is turned around | none |
| Same table | .54* | Marker: .54n | none |
| Efficiency of six domains (`ebfe1f9a67`) | six rows | MinerU: one row, with six names in one cell and 18 numbers in the next | none |
| Test statistics (`29c8f321b9`) | 0.46 and, below it, < 2.2e-16 | MinerU: "0.46< 2.2e-16" in one cell | none |
| Path model (`b5c5b8661b`) | INTMRK→BRDORT | both: INTMRKBRDORT, the arrow is lost | none |

Our file has all five right. It is not flawless there either: it marks the first table as doubtful although every value is right, because the
PDF's own text is damaged at that place (it stores the star as an "n"). A false alarm costs a look at the page; a lost minus sign costs a wrong result.

These five were picked to show what kinds of error happen, not how often. The other way round, there were 9 table tests that MinerU passed and we did not, against 33 that only we
passed; with Marker it was 11 against 61. Two of our failures are tables whose text we gave as plain lines. Three come from one chemistry table
(`144a1fd7a9`): its values are right, but two printed lines stand in one cell. On another page (`c45171e39a`) our file **lost 39 values and 13
dates that can be seen on the page**; MinerU and Marker each passed a test there. The causes of both have been repaired since.

## The closest tool: quotable

[quotable](https://github.com/cmhac/quotable) (first released on 16 October 2026) checks tables in much the same way: an AI reads the table, fixed code looks up each value and its position in the PDF's text, and flagged cells are read again. It also looks for rows the AI
left out. We read its documentation and parts of its code; we did not run it, because it needs an API key that bills per request, and we found no published measurements. So we do not know which of the two checks is better. It does another job: it turns the tables of a PDF into data for a program. paper2ai turns a whole paper, with text, figures, formulas
and pages to cite, into a file for an AI assistant, and runs with an existing subscription.

## Their mistakes, and what ours does instead

We read the code of MinerU 4.4.6 and Marker 2.2.1 to find where such mistakes come from. Nearly all are silent: a rule is sure of itself, something disappears or shifts, and the file does not
say so. No code was taken over.

| Their mistake | The cause in their code | Ours |
|---|---|---|
| Marker: "−.34" becomes ".34" | odd character codes count only when they are 0.5% of a page | judges every character; a lost minus is an error |
| Marker: ".54*" becomes ".54n" | only digits are suspected of a wrong code | the AI's star stays, the table is marked doubtful |
| MinerU: six rows in one | the check counts only lines that are one plain number | looks for blank strips, drawn lines and new lines at one height in several cells, and asks the AI again; misses 1.4% of such planted errors |
| Both: the arrow in "INTMRK→BRDORT" is lost | arrows of the font Wingdings are not decoded | kept |
| MinerU: real text dropped as header or footer | the layout model's label decides alone | a long line that stands on one page only goes back into the text; everything left out is listed in `report.json`. Ours had this fault too |
| MinerU: joins two tables across pages if their columns are equal in number | no comparison of what the columns are | pieces stay apart, so the page can be cited; the column names are written above the second |
| Marker: "in3", "R2" | size and height of a letter are not kept | raised and lowered letters are marked |

**Where they stay ahead:** headers and footers, speed (Marker only: on the 60 papers of the newest test MinerU 4.5.5 and ours both took 30 s a paper), no AI account, and with MinerU formulas inside a sentence, which it writes as LaTeX; ours are plain text with raised and lowered letters and simple fractions.
What we learnt from them helped whole papers; it did not raise our score on the benchmark.

## Why our tables come out better

1. **Two sources for each table, not one.** An AI sees the picture and gives rows and columns. The PDF gives every printed word and its
   exact place. The program compares both, cell by cell.
2. **Fixed rules decide, not an AI's opinion.** Is every printed number in the table, once, in the right row and column? Is anything there
   that is not printed? A lost minus sign counts as an error like a wrong digit.
3. **If they disagree, the table is read again** with the disagreement named. What the printed words prove stays marked "doubtful" if it still does not match,
   with the cells named and the printed text added. What is only a hint, such as "these may be two rows", is left to the AI after its second look, and the file says so.
4. **Running text is copied, never retyped**, so an AI cannot change it on the way. In tables the AI's spelling stays as long as every letter, digit and sign agrees with the PDF.

**How well the check works.** We planted 9,129 errors of 25 kinds in 399 tables of a library of 107 papers (program of 26 December):

| Planted error | Planted | Refused | Only asked about again, or noted | Missed |
|---|---|---|---|---|
| All | 9,129 | 6,726 | 2,323 | **80 (0.9%)** |
| A digit, sign, star or dash changed, added or lost inside a value | 2,107 | 2,090 | 9 | 8 (0.4%) |
| A value, a dash or a whole row lost, or words added | 2,536 | 1,856 | 667 | 13 (0.5%) |
| A value in the wrong row or column | 2,410 | 2,288 | 116 | 6 (0.2%) |
| Two rows or two columns written as one | 2,076 | 492 | 1,531 | 53 (2.6%) |

An earlier count on 261 of these tables gave 0.6%; in 311 tables of new papers it is 0.3% (11 of 4,131).

"Only asked about again" means that the AI is asked to look a second time and then decides. In 40 such tests with a planted error, Sonnet corrected
39 and Haiku 35.

**And how often it doubts a right table.** In the finished files of all 107 papers of that library, 11 of the 445 tables with text (2.5%) are marked doubtful. Most of them, perhaps
all, are right: 28 earlier doubts were compared with the page, and every one was a false alarm. After that the causes were repaired as far as
they were general. What is left comes mostly from damaged fonts, for example a PDF that stores "€" as the letters A and C. (An earlier version of
this page said "0 of 219 right tables refused". That number was worthless: the 219 had been chosen because the check had accepted them.)

The rules were written while looking at these same tables, so expect somewhat more misses and false alarms on others.

## Differences at a glance

| | paper2ai | MinerU 4 | Marker 2.2 |
|---|---|---|---|
| Checks a table against the PDF and shows the result | **yes, beside each table** | none found | a score inside the program, not shown |
| Figures | values, labels and arrows as text, estimates marked with ~ | charts and descriptions in `advanced` only | with an added AI |
| Page to cite | the page of the PDF and the **printed** page number | printed page in its full output, off by default | page of the PDF |
| List of all papers with title and abstract | yes, with a guide for the AI | a searchable library | no |
| AI account needed | yes, or a model on your own computer | **no** | **no** |
| Leaves your computer | pictures of tables, figures and formulas go to the AI you choose | **nothing** | **nothing** |
| Scanned pages | an AI copies them, marked as unchecked; where a page is hard to read it says so and marks doubtful numbers with [?] | yes | yes |
| Licence | MIT | [Apache 2.0 with extra terms](https://github.com/opendatalab/MinerU/blob/master/LICENSE.md) | code Apache 2.0, [models restricted for larger firms](https://github.com/datalab-to/marker#commercial-usage) |

Checking against the PDF is not our invention: besides quotable, Datalab, the company behind Marker, offers a check
[in its paid cloud](https://www.datalab.to/pricing). Among the converters for whole papers that we ran, none shows such a verdict beside the table.

## Without an account: Qwen on your own computer

With the free model Qwen 3.5 9B in place of Claude, our program passed 87.8% of the same 246 table tests, with the 4B model 86.6%; MinerU 79.7%, Marker 69.1%. The lead over MinerU is 8.1 points, but anything from −0.4 to 17.4 is possible,
and our program had been repaired after a look at these pages, so this is a good sign and not proof. It takes about a minute for a page with tables, MinerU about 4 seconds. Details: [RESULTS.md](../evaluation/RESULTS.md).

## Converting: speed and price

| | Speed | Price of 1,000 pages |
|---|---|---|
| paper2ai, Sonnet 5.6 | about half a minute for one paper; ten papers together in about 140 s | about $16 at list prices in our first library ($43.27 for 2,683 pages, $0.40 a paper); $0.57 to $0.80 a paper in newer tests, $0.28 to $0.51 in save mode. Nothing extra within a Claude subscription, but it uses up part of its allowance |
| paper2ai, Haiku 5.5 | not compared under equal conditions | at most $3.60, for pages with tables |
| MinerU `standard` | about 4 s a page on an M4 Pro laptop | free |
| Marker `fast` | 5.4 pages a second on the same laptop | free |
| Datalab cloud, "balanced" | not measured | [$4](https://www.datalab.to/pricing) |
| LlamaParse | not measured | [$1.25 to $31.25](https://developers.llamaindex.ai/llamaparse/general/pricing/index.md) |
| Mistral OCR 4 | not measured | [$4](https://mistral.ai/news/ocr-4) |

## When to take which

- **Take Marker or MinerU** if nothing may leave your computer, if you have thousands of papers and no budget, or if you mainly need the text.
- **Take paper2ai** if wrong numbers would hurt: comparing results across studies, checking claims, filling a table for a review. It is much slower than Marker and
  needs an AI, but it tells you which tables to look at yourself.

## Measure it again

```bash
python evaluation/olmocr_bench.py list BENCH_DIR --split final
```

prints the pages. Convert them with each tool into `<tool>/<category>/<name>.md`, then:

```bash
python evaluation/compare_tools.py BENCH_DIR ours mineru marker-fast
```

MinerU: `mineru-kit parse pages -o out --tier standard`. Marker: `marker pages --output_dir out --mode fast --disable_image_extraction`. Pictures
stored inside MinerU's files were taken out before scoring; no text was changed.

# Results

**Three measures, never to be mixed:** (1) *Converting*: what it takes to make the file from the PDF, in price, tokens and time, once for each paper. (2) *Correctness of the file*: whether its text, tables and figures are the same as on the printed page; no question is asked. (3) *Asking*: what a question to an AI about the finished file takes, in tokens, price and time, and whether the answer is right. A right answer does not prove a right file, because an AI may open pictures or see through a mistake.

Newest first. AI in all runs unless noted: Antigravity with `gemini-helium-low`, one run per file. Machine: a Mac laptop with 24 GB
of memory. "Old" is the pipeline before the rebuild, run with the same AI. Its scripts are not in this repository.

## 30 Dec 2026: what each part of the table check finds (no AI)

**What is measured: correctness of the file,** or rather the check that guards it. `ablate_check.py` replayed the 72 papers (1,431 pages) from the kept answers of Claude Sonnet 5.6 (low). Of 385 tables 374 ended as verified, 9 doubtful, 2 unchecked; 365 were verified at the first answer. In these, up to two errors of each kind were planted: 9,710. Then one part of the check was switched off at a time.

| Errors that passed unnoticed | value changed, 2,700 | lost or added, 2,754 | wrong place, 2,190 | merged rows or columns, 2,066 | all, 9,710 |
|---|---|---|---|---|---|
| **All parts on** | 9 | 13 | 6 | 45 | **73 (0.8%)** |
| without looking for lost words | 22 | 1,826 | 6 | 46 | 1,900 |
| without looking for added text | 532 | 13 | 6 | 45 | 596 |
| without comparing disputed words | 803 | 13 | 6 | 45 | 867 |
| without the test of the place | 9 | 13 | 2,130 | 48 | 2,200 |
| without lone dashes and powers | 9 | 131 | 6 | 47 | 193 |
| without the test for merged rows and columns | 9 | 13 | 6 | 1,704 | 1,732 |
| simple test: is every number printed somewhere in the area? | 1,263 | 2,626 | 2,090 | 1,976 | 7,955 (81.9%) |

With all parts on, 5,989 were refused, 2,399 only asked about, and in 1,249 the check itself put back what the PDF holds (mostly a dash or a raised digit). The simple test also refused 17 of the 365 tables as they were. Some of these papers had been used to improve the program, and the tables are ones the check had accepted, so new papers may fare worse.

**Converting:** the 72 papers took 1,182 answers of the AI, 0.83 a page, with 1,662 output tokens on average.

**Numbers of the paper that stand nowhere else here.** Descriptions of figures (quote lines) are 28.0% of the characters of these 72 files, tables 4.6%; in the library of 107 papers it had been 15% and 6%. Asking: a step of Claude Code began with about 17,000 tokens; the two judges of 30 December agreed on 1,156 of 1,170 answers; without the note "check image before quoting" pictures opened at nine first questions fell from 5 to 0; told to read a paper in one piece, single tasks with Haiku rose from 2 to 17 cents; with the pictures inside the question and a short prompt, converting took 55% fewer tokens, cost 11% more, and one table came out shifted.

## 30 Dec 2026: asking, with one Markdown file and nothing else

**What is measured: asking.** The AI gets one converted file, called `paper.md`, in an otherwise empty folder: no pictures, no PDF, no other papers. It answers all questions about this paper, one after the other. The same 20 papers and 117 questions as on 29 December (82 on figures, 23 on tables, 12 on text), files of the new version. Two AI judges (Claude Opus and Sonnet) marked the answers without knowing the program; right means that both said so. One run.

| Right answers, of 117 | Sonnet 5.6, high | figures, 82 | ten papers used to improve / ten others, 59 / 58 | tokens | cents | seconds | Opus 5.6, medium | figures, 82 | used / new | tokens | cents | seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **paper2ai** | **110 (94.0%)** | 75 | 57 / 53 | 48,937 | 4.5 | 7.4 | **115 (98.3%)** | 80 | 58 / 57 | 40,679 | 5.6 | 5.8 |
| MinerU `advanced` | 75 (64.1%) | 40 | 38 / 37 | 55,408 | 5.0 | 9.7 | 76 (65.0%) | 41 | 38 / 38 | 46,603 | 6.5 | 7.1 |
| MarkItDown | 62 (53.0%) | 27 | 38 / 24 | 52,546 | 4.1 | 8.4 | 62 (53.0%) | 27 | 38 / 24 | 44,787 | 6.2 | 6.0 |
| Marker `fast` | 61 (52.1%) | 26 | 33 / 28 | 59,884 | 4.9 | 9.0 | 61 (52.1%) | 26 | 33 / 28 | 51,436 | 6.9 | 6.7 |
| MinerU `standard` | 55 (47.0%) | 20 | 31 / 24 | 56,186 | 4.9 | 9.0 | 54 (46.2%) | 19 | 31 / 23 | 50,134 | 6.9 | 6.5 |

- **Lead of paper2ai in points** (95%, papers drawn again). Sonnet: MinerU `advanced` 29.9 (18.6 to 41.0), MarkItDown 41.0 (28.6 to 52.9), Marker 41.9 (30.3 to 53.0), MinerU `standard` 47.0 (36.0 to 56.9). Opus: 33.3 (22.0 to 45.6), MarkItDown 45.3 (32.8 to 57.3), Marker 46.2 (33.6 to 57.8), MinerU `standard` 52.1 (40.5 to 62.4).
- All 35 questions about tables and text were answered right from every file. Most of the others' misses are "not found".
- Our seven misses with Sonnet: the judges differed on five (one of them said right each time), two were partly right. None was called wrong by both. With Opus two were partly right.
- With pictures or the PDF at hand the same AIs make up for a file: see the 117 questions of 29 December.
- The plain PDF was not asked in this way. The 200 conversations took about $65 at list prices.

| | Wrong, both judges: Sonnet, Opus | Right page named, of 117 | 100 right answers |
|---|---|---|---|
| **paper2ai** | 0, 0 | 100, 102 | $4.73, $5.72 |
| MinerU `advanced` | 3, 9 | 16, 28 | $7.78, $10.05 |
| MarkItDown | 1, 2 | 79, 91 | $7.74, $11.72 |
| Marker `fast` | 2, 1 | 55, 81 | $9.33, $13.17 |
| MinerU `standard` | 1, 1 | 17, 27 | $10.47, $14.85 |

The page is counted by a program: whether the page named holds the number of the PDF page or the printed page on which the figure, table or passage of the key stands. An answer that also stands on another page counts as a miss, for every file. The price of 100 right answers is what all questions cost, divided by those answered right; converting is not in it.

## 29 Dec 2026: faster, a new search, a guide for each folder

**What changed in the program:** several papers of a folder are converted at once; the search finds the paper first and shows whole passages; it comes on by itself from 20 papers; every folder with 2 or more papers has a guide (`CLAUDE.md`, `AGENTS.md`); in save mode figures go to the strong model at once.
Sonnet is Claude Sonnet 5.6 (low effort to convert, high to ask), Haiku is Claude Haiku 5.5 (low). Prices as the Claude app reports them. Two models of Claude judged, without knowing whose file it was.

**Correctness of the file: facts against the printed page.** 16 papers that played no part in the improvements of 29 December (the repair of how figures are found, on 28 December, had been checked on them too), 23 figures with 319 facts, 15 tables with 209:

| | Figures: right | missing | wrong | unclear | Tables: right |
|---|---|---|---|---|---|
| **paper2ai, standard** | **315 (98.7%)** | 4 | 0 | 0 | 209 |
| paper2ai, save mode | 315 (98.7%) | 4 | 0 | 0 | 209 |
| MinerU, advanced | 185 (58.0%) | 97 | 23 | 14 | 207 |
| Marker, `fast` | 122 (38.2%) | 183 | 1 | 13 | 205 |
| MinerU, standard | 77 (24.1%) | 235 | 0 | 7 | 207 |

In clean tables there is no advantage. Much of what the others have right about figures comes from the caption and the text around it. MinerU standard saves the figures as pictures beside its file; they did not count here.

**The 20 papers of the README.** Ten papers on which the program was improved that day, and ten that played no part in it (they are also among the 16 above). The repair of 28 December had been checked on all 20. 420 pages; 24 figures with 331 facts, 17 tables with 237:

| Correctness of the file: right | paper2ai | MinerU `advanced` | Marker `fast` | MinerU `standard` |
|---|---|---|---|---|
| Figures, all 331 facts | **327 (98.8%)** | 150 (45.3%), 26 wrong | 99 (29.9%) | 77 (23.3%) |
| of these the ten papers used, 149 | 148 | 58 | 43 | 40 |
| of these the ten other papers, 182 | 179 | 92 | 56 | 37 |
| Tables, 237 facts | 237 | 236 | 236 | 236 |

**Asking about the same papers:** 117 questions (82 on figures, 23 on tables, 12 on text), pictures at hand for every program that saves them. Right means that both judges said so:

| The AI reads | Haiku: right | used, 59 | new, 58 | tokens | cents | seconds | Sonnet, high: right | tokens | cents | seconds |
|---|---|---|---|---|---|---|---|---|---|---|
| **paper2ai, new** | **107 (91.5%)** | 52 | 55 | 56,169 | 0.22 | 5.7 | **115 (98.3%)** | 65,454 | 5.2 | 8.1 |
| paper2ai, version of 28 December | 104 (88.9%) | 53 | 51 | | | | 115 (98.3%) | | | |
| paper2ai without any AI | 92 (78.6%) | 47 | 45 | 74,429 | 0.23 | 7.2 | 114 (97.4%) | 84,031 | 5.5 | 10.2 |
| The plain PDFs | 87 (74.4%) | 44 | 43 | 94,037 | 0.26 | 11.2 | 113 (96.6%) | 115,720 | 6.2 | 14.6 |
| MinerU `standard` | 81 (69.2%) | 38 | 43 | 97,081 | 0.27 | 8.5 | 111 (94.9%) | 103,941 | 6.2 | 11.8 |
| MinerU `advanced` | 80 (68.4%) | 42 | 38 | 94,556 | 0.27 | 7.5 | 115 (98.3%) | 105,253 | 6.1 | 11.8 |
| MarkItDown | 58 (49.6%) | 33 | 25 | 80,534 | 0.24 | 7.3 | 61 (52.1%) | 82,649 | 5.5 | 9.6 |
| Marker `fast` | 52 (44.4%) | 28 | 24 | 89,829 | 0.27 | 6.9 | 60 (51.3%) | 79,771 | 5.4 | 10.3 |

**The same 117 questions, asked by Claude Opus 5.6 at medium effort** (our files of 28 December; Opus was not asked with the new version):

| The AI reads | Right | Tokens | Cents | Seconds |
|---|---|---|---|---|
| **paper2ai, version of 28 December** | 116 (99.1%) | 79,261 | 8.9 | 8.1 |
| MinerU `advanced` | 116 (99.1%) | 90,536 | 9.7 | 10.3 |
| The plain PDFs | 115 (98.3%) | 85,865 | 10.1 | 14.1 |
| MinerU `standard` | 114 (97.4%) | 84,623 | 9.3 | 10.5 |
| paper2ai without any AI | 113 (96.6%) | 70,815 | 8.2 | 7.9 |
| MarkItDown | 60 (51.3%) | 71,809 | 8.5 | 8.2 |
| Marker `fast` | 60 (51.3%) | 76,556 | 9.0 | 8.3 |

- **What Sonnet's right answers show.** It may open pictures. Of the 82 questions about figures it opened one for the question itself, or had opened one earlier in the conversation, or neither: MinerU `advanced` 43, 36, 3; `standard` 41, 38, 3; the PDFs 44, 36, 2; paper2ai without an AI 32, 45, 5; **paper2ai 15, 21, 46** (all 46 right); Marker and MarkItDown, which save no pictures, 0, 0, 82 (25 and 26 right). So the 98.3% with MinerU `advanced` measure the eyes of Sonnet more than the file.
- **Can the file alone answer?** 74 points that the questions about figures need, looked for in the text of each file: paper2ai 73 (98.6%), MinerU `advanced` 32 (43.2%), Marker 9 (12.2%), MinerU `standard` 8 (10.8%). For the questions about tables, 21 points: paper2ai 17, with 3 on which the judges differed and 1 missing; the others 20, with 1 on which the judges differed.
- Tokens, cents and seconds are for the 101 questions that stood at the same point of a conversation for every program, because a first question costs two to three times a later one.
- Lead with Haiku in points (95%, papers drawn again): the PDFs 17.1 (9.5 to 24.4), MinerU `standard` 22.2 (14.0 to 30.8), `advanced` 23.1 (14.5 to 32.2). With Sonnet: 1.7 (−1.7 to 6.1), 3.4 (0.0 to 9.6), 0.0 (−2.5 to 2.5).
- "New" is the program as it stood when these questions were asked on 29 December: the ten used papers with the third round of the new search, the ten new ones with the next version (Sonnet once more with the last change to the words about estimated values). Our files lay in a folder of 72 papers, as did those of the others. Ours were asked in 34 conversations about these papers alone, the others in the larger test below.

**Converting: one paper.**

| | Ten papers | Six papers with many figures |
|---|---|---|
| Standard, Sonnet alone | 276,000 tokens, $0.57 | 335,000 tokens, $0.80 |
| Save mode | Sonnet 112,000 and Haiku 195,000, $0.28 | Sonnet 240,000 and Haiku 112,000, $0.51 |

Ten papers together took about 140 s, before 335 s, with the same files byte for byte. One paper alone is not faster (about 33 s).

**Asking: comparing, reviewing, writing with sources.** Six papers in a folder, 12 tasks worth 102 points. The points were written from the pages and checked by a second reader.

| The AI reads | Sonnet: right | Tokens | Price of a task | Haiku: right | Tokens | Price of a task |
|---|---|---|---|---|---|---|
| paper2ai with the guide | 102, 102 | 203,000 and 212,000 | $0.30 | 98 to 101 | | $0.015 to $0.017 |
| paper2ai without the guide | 102, 102 | 275,000 and 281,000 | $0.35 and $0.36 | 100 to 102 | 342,000 and 369,000 | $0.021 and $0.022 |
| The plain PDFs | 101 | 487,000 | $0.44 | 99 | 623,000 | $0.025 |
| MinerU, standard | 97 | 613,000 | $0.51 | 95 | 695,000 | $0.030 |

- **With Haiku the guide costs one or two points of 100** and saves a quarter of the price. With Sonnet no loss was seen. For the test the guide was handed to the AI at the start, as Claude Code does by itself; it was not yet measured inside that app.
- The lead over the PDFs in right points is too small to call proven.

**Asking: checking drafts against 72 papers.** 39 drafts, 190 sentences, half of them false.

| | Right verdicts | Tokens for a draft | Price of a draft |
|---|---|---|---|
| Haiku, paper2ai with search | 188 | 157,000 | $0.012 |
| Haiku, paper2ai without search | 188 | 408,000 | $0.018 |
| Haiku, the plain PDFs | 188 | 524,000 | $0.018 |
| Haiku, MinerU standard | 179 | 608,000 | $0.021 |
| Sonnet, paper2ai with search | 187 | 211,000 | $0.27 |
| Sonnet, paper2ai without search | 187 | 276,000 | $0.31 |

The first try with the new search gave 184 of 190 with Haiku. Answers to five questions at once had been cut off, and names of authors shortened. The table shows the repaired version on the same drafts, so it is no clean score.

**Asking: when search pays** (the 12 tasks, Haiku): nothing gained with 6 papers; $0.022 instead of $0.024 with 20; $0.020 instead of $0.022 with 72. So it is used from 20 papers on, a cautious choice between the measured points.

**Not measured:** Opus with this version, finding all studies on a topic with the new search, other companies' AIs as askers or judges, Windows and Linux.

## 28 and 29 Dec 2026: 72 papers, 467 questions, every setting

**What ran.** 72 papers from arXiv and publishers, converted by every program in the settings below, unchanged and as its maker offers it. Then 467 questions (339 on figures, 87 on tables, 41 on text; 28 of them asked twice, so 495 answers for each way and AI), in 73 conversations with all 72 papers in the folder. Keys were written from the printed page and answered blind by a second AI. Two AI judges (Claude Opus and Sonnet) marked every answer without knowing the program. "Right" means that both said so; where they differ it does not count.

**Read this first**

- **Pictures were at hand,** as in normal use: MinerU and paper2ai save them beside the file, and an AI can draw the pages of a PDF. Sonnet and Opus opened one in 66 to 73 of 73 conversations with every file that has any. So their columns show how well they see more than how good a file is. Haiku opened one in 9 with ours, 62 with MinerU `standard`, 59 with the PDFs.
- **Not a clean score for ours.** On 28 December we repaired how paper2ai finds figures, on these same 72 papers. The test of the files with 16 papers, in the entry of 29 December, is cleaner: they played no part in the improvements after that repair. It is not a test on papers that nobody had opened.
- The test was stopped on 29 December to improve the program. Ways that were not marked completely are left out and named below. The version tested is the one before the new search and the guide.

| Asking: right answers, of 495 | Claude Haiku 5.5, low | figures, 359 | tables, 95 | text, 41 | tokens | cents | seconds | Sonnet 5.6, high | Opus 5.6, medium |
|---|---|---|---|---|---|---|---|---|---|
| **paper2ai, standard** (Claude Sonnet) | **87.7%** | 303 | 90 | 41 | 77,538 | 0.23 | 6.1 | 98.8% | 99.6% |
| paper2ai, first version of the search | 88.5% | 306 | 91 | 41 | 108,025 | 0.31 | 9.5 | 99.0% | 99.2% |
| paper2ai, converted by Gemini (`gemini-helium-high`) | 86.5% | 297 | 90 | 41 | 81,675 | 0.24 | 6.4 | | |
| paper2ai, old save mode with search | 81.2% | 273 | 89 | 40 | 107,343 | 0.31 | 7.2 | | |
| paper2ai, old save mode (Haiku read the figures first too) | 80.0% | 266 | 90 | 40 | 78,807 | 0.23 | 6.7 | | |
| paper2ai, converted by Claude Haiku alone | 78.8% | 261 | 89 | 40 | 79,652 | 0.23 | 7.7 | | |
| paper2ai, converted by ChatGPT (`gpt-6.1-terra`) | 78.4% | 258 | 90 | 40 | 76,345 | 0.22 | 6.2 | | |
| The plain PDFs | 76.4% | 248 | 90 | 40 | 102,162 | 0.27 | 10.9 | 97.8% | 98.6% |
| paper2ai without any AI | 74.3% | 236 | 91 | 41 | 80,929 | 0.23 | 6.7 | 98.4% | 98.8% |
| MinerU 4.5.5, `standard` | 71.3% | 226 | 87 | 40 | 103,071 | 0.28 | 7.7 | 96.4% | 98.4% |
| MinerU 4.5.5, `advanced` | 69.9% | 217 | 89 | 40 | 99,132 | 0.27 | 7.6 | 97.6% | 99.0% |
| Marker 2.2.1, `fast` | 45.5% | 98 | 89 | 38 | 93,436 | 0.26 | 7.0 | 53.5% | 55.6% |
| MarkItDown 0.1.10 | 45.1% | 97 | 87 | 39 | 84,214 | 0.23 | 7.2 | 49.9% | 51.5% |

Tokens, cents and seconds are for one question with Haiku. The published version of 26 December: Sonnet 98.0%, Opus 99.4%.

**Lead of paper2ai standard in points** (95% interval, whole conversations drawn again):

| Against | Haiku | Sonnet | Opus |
|---|---|---|---|
| The plain PDFs | 11.3 (5.6 to 17.7) | 1.0 (−0.6 to 2.9) | 1.0 (−0.2 to 2.4) |
| MinerU `standard` | 16.4 (10.8 to 22.0) | 2.4 (0.4 to 4.8) | 1.2 (−0.2 to 2.9) |
| MinerU `advanced` | 17.8 (12.4 to 23.6) | 1.2 (0.0 to 2.6) | 0.6 (−0.4 to 1.7) |
| Marker `fast` | 42.2 (35.7 to 48.9) | 45.3 (37.6 to 52.7) | 44.0 (36.2 to 51.3) |
| MarkItDown | 42.6 (36.2 to 49.0) | 48.9 (41.5 to 56.0) | 48.1 (41.2 to 55.1) |

- **The figures make the difference.** On tables and text all files are close, with every AI.
- **One question with Sonnet:** ours 95,564 tokens, 4.8 cents, 9.0 s; MinerU `standard` 114,706, 5.6 cents, 11.5 s; the PDFs 121,410, 5.5 cents, 13.6 s. With Opus the prices are close (7.9, 8.2 and 8.0 cents).
- **Which AI should convert?** Claude Sonnet and Gemini gave about equally good files (1.2 points apart, −1.7 to 4.3). ChatGPT was 9.3 points behind (5.2 to 14.1), Haiku alone 8.9. That is why save mode now gives the figures to Sonnet at once.

**Asking: 39 drafts against the same 72 papers,** 190 sentences, half of them false. Right verdicts:

| | Haiku | tokens | cents | seconds | Sonnet | Opus |
|---|---|---|---|---|---|---|
| **paper2ai with the new search** | 188 | 156,505 | 1.2 | 23 | 187 | |
| paper2ai, standard | 188 | 408,185 | 1.8 | 38 | 187 | 190 |
| paper2ai, first version of the search | 188 | 297,775 | 1.6 | 44 | 189 | 190 |
| paper2ai, converted by Gemini | 188 | 427,639 | 1.8 | 40 | | |
| paper2ai, old save mode | 188 | 423,637 | 1.8 | 37 | | |
| paper2ai without any AI | 187 | 433,993 | 2.0 | 42 | 188 | 190 |
| paper2ai, converted by Haiku alone | 187 | 400,164 | 1.8 | 42 | | |
| paper2ai, converted by ChatGPT | 185 | 423,250 | 1.8 | 39 | | |
| paper2ai, old save mode with search | 183 | 305,201 | 1.7 | 33 | | |
| The plain PDFs | 188 | 524,407 | 1.8 | 86 | **190** | 190 |
| MinerU `flash` | 188 | 611,675 | 2.2 | 53 | | |
| MinerU `basic` | 183 | 604,451 | 2.2 | 55 | | |
| MinerU `advanced` | 182 | 595,652 | 2.1 | 49 | 187 | 190 |
| MinerU `standard` | 179 | 607,639 | 2.1 | 50 | 189 | 190 |
| Marker `fast` | 165 | 694,110 | 2.9 | 67 | 163 | 164 |
| MarkItDown | 164 | 476,562 | 1.9 | 60 | 164 | 166 |
| MarkItDown with its OCR plugin | 163 | 380,826 | 2.1 | 50 | | |

ChatGPT (`gpt-6.1-terra`) had 188 of 190 right with the plain PDFs. Pictures were at hand here too.

**Computer:** MacBook Pro (Mac16,8), Apple M4 Pro, 14 processor cores (10 fast, 4 efficient), 20 graphics cores, 24 GB, macOS 27.0.1, Python 3.13.1.

**Converting: seconds for ten papers in one call,** chosen by type, from 0 to 28 figures each; the middle of three rounds, one program at a time, with the asking of the tests running beside it. MarkItDown 23, paper2ai without an AI 35, MinerU `flash` 45, Marker `fast` 48, MinerU `basic` 113, **paper2ai standard 140** (125 to 164, it depends on how fast Claude answers), MinerU `standard` 265, `advanced` 1,223.

**Correctness of the file: lines of text letter for letter,** counted without an AI: 46,207 printed lines of the 72 papers, looked for in each file. Not found exactly as printed: paper2ai without an AI 666 (98.6% exact), with Claude Sonnet 667, MinerU `flash` 1,298 (97.2%), Marker `fast` 2,617 (94.3%), MinerU `advanced` 2,627 (94.3%), `standard` 2,777 (94.0%), `basic` 2,848 (93.8%), MarkItDown with its plugin 6,964 (84.9%), MarkItDown 7,098 (84.6%). This is not lost text: most of these lines are there, but written differently, often a formula in LaTeX or an accent.

**paper2ai without an AI against the others** on the 20 papers, in points (95%, papers drawn again). Haiku: the PDFs +4.3 (−3.5 to 11.9), MinerU `standard` +9.4 (0.0 to 19.7), `advanced` +10.3 (1.7 to 19.3), MarkItDown +29.1 (15.5 to 42.2), Marker +34.2 (22.0 to 47.0). Sonnet: +0.9 (−1.7 to 3.6), +2.6 (0.0 to 7.9), −0.9 (−2.6 to 0.0), +45.3, +46.2. On all 72 papers with Haiku (first table) it lies between the PDFs and MinerU, close to both.

**Begun and not finished, so without a number:** questions from the files of MinerU `flash` and `basic` and of MarkItDown with its plugin (answered, not marked); MarkItDown's plugin with an AI, Marker's AI feature and its modes `balanced` and `vllm`; Gemini and ChatGPT as the AI that asks; all files as text alone, without pictures.

## 27 Dec 2026: the benchmark, 60 new papers, seven ways, seven needs of a researcher

Everything stands in [BENCHMARK-RESULTS.md](BENCHMARK-RESULTS.md); the plan, written before: [BENCHMARK.md](BENCHMARK.md). In short: tables right in the file 99.4% (MinerU 4.5.5 82.8%, Marker 56.9%, MarkItDown 24.1%); right page to cite 91% (PDFs 76%, MinerU 40 to 78%);
one file and nothing else 115 of 116 (PDF 111, MinerU 86); a draft checked by Haiku 134 of 134 (PDFs 131, MinerU 126 to 128), by Sonnet level. No difference shown in copying difficult tables and in finding all studies that fit. Without an AI as judge our tables are level with MinerU's.

## 26 Dec 2026: is the converted library easy for an AI to use, and does it help somebody who writes?

> **Corrected on 27 December 2026: the numbers of the PDFs for time, tokens, dollars and figures are void here.** The AI could not open pictures of pages it had saved in the computer's temporary folder. That cost the PDFs time, tokens and answers about figures. Right answers to the PDFs are a lower bound. The sound comparison: [BENCHMARK-RESULTS.md](BENCHMARK-RESULTS.md).

Plan, written before: [PLAN-writing.md](PLAN-writing.md). Script: `ask_paragraphs.py`. 16 paragraphs of 5 sentences, each citing another paper of the library of 107; 33 of the 80 sentences were made false in one point. One chat for each paragraph.

| For each paragraph | Right verdicts, 80 | False ones caught, 33 | rightly corrected | Right page, 54 | Tokens read | Seconds | Dollars |
|---|---|---|---|---|---|---|---|
| Sonnet, paper2ai (`new`) | 80 | 33 | 33 | 47 | 152,027 | 24.0 | 0.1825 |
| Sonnet, PDFs | 79 | 33 | 33 | 52 | 272,142 | 48.4 | 0.2428 |
| Haiku, paper2ai (`new`) | 77 | 32 | 32 | 43 | 415,030 | 44.3 | 0.0167 |
| Haiku, paper2ai with the old list (`ours`) | 75 | 31 | 30 | 44 | 493,773 | 48.9 | 0.0181 |
| Haiku, PDFs | 76 | 31 | 31 | 44 | 671,442 | 70.0 | 0.0212 |
| Haiku, MarkItDown | 78 | 33 | 33 | 38 | 585,388 | 75.5 | 0.0213 |
| Haiku, Marker | 71 | 29 | 29 | 23 | 448,259 | 51.9 | 0.0183 |

- **Against the PDFs no difference in verdicts** (right only with ours 1 and 4, only with the PDFs 0 and 3; p = 1 for both models), but 0.56 (0.48 to 0.65) and 0.62 (0.51 to 0.75) times the tokens, 0.50 (0.45 to 0.55) and 0.63 (0.56 to 0.71) times the time, and 0.75 (0.68 to 0.83) and 0.79 (0.71 to 0.88) times the dollars (Sonnet, Haiku; intervals from drawing paragraphs again).
- **The new first file against the old list** (Haiku): 0.84 times the tokens (0.72 to 0.99), 0.92 times the dollars (0.85 to 1.01), 77 against 75 verdicts. It stays.
- **Pages to cite were worse with ours** with Sonnet: 47 against 52 of 54. See below.
- MarkItDown's files were enough for these sentences (78); all of them come from running text. Marker's lowest place comes partly from papers it could not convert.
- The verdict that Sonnet missed with the PDFs is arguable: it called a true sentence wrong because it said "Harari and colleagues" for two authors.
- Converting the 107 papers had cost $43.27 at list prices. At about $0.06 saved for each paragraph (Sonnet) that is paid back after some 700 paragraphs, so money is no reason to convert.
- Limits: one library, one field, one run each; the false sentences were written by an AI and concern running text, not tables or figures.

**Why the first file of the folder changed.** In the 165 questions of the library test each model opened our list `papers.md` in only 22. The AIs begin with `ls -R . | head -100`, and the list stood behind 107 papers. Now it is called `00-START-HERE.md`, stands first, and says how to search, cite and trust the files.

**Page numbers: the weak point, and its repair.** Six of the seven wrong pages of Sonnet with our files had one cause: our program did not know three kinds of printed page number. IEEE Access counts beyond 99,999 ("112827"), ACM journals print the article before the page ("15:8"), and on one of these the number stood lower than the margin
we searched, because the page has wide white borders. The AI had cited what our file said. All three are repaired. The same 16 paragraphs again with the repaired files (`final`), so this is **no clean score**:

| Repaired files | Right verdicts, 80 | Right page, 54 | Tokens read | Seconds | Dollars |
|---|---|---|---|---|---|
| Sonnet | 80 | **54** (47 before; PDFs 52) | 154,221 | 24.8 | 0.1786 |
| Haiku | 78 | **53** (43 before; PDFs 44) | 393,249 | 47.0 | 0.0167 |

The one page that Haiku still gets "wrong" is probably a fault of the key.

**All 227 papers again with these changes:** no sentence, table, figure or formula differs, and every verdict is the same (1,119 tables verified, 36 doubtful). Changed are page numbers in 5 files, the line numbers in the lists of contents, and notes: one question about many cells is now written once instead of up to 20 times.
An agent told to break the changes then found six faults, among them false page numbers from headings on pages with wide borders, a sentence in the first file that was not true for scans, and two papers "Müller.pdf" of which one was lost when saved together. Those that could mislead an AI or lose a paper were repaired, each with a test. Left: an old `papers.md` of an earlier version stays beside the new list, and the list stays when all papers but one are deleted. The paragraphs were not asked again after that.

**What the files consist of** (107 papers, 11.3 million characters): running text 58.4%, references 17.6%, figures 15.2%, tables 5.9%, head and contents 2.6%, page marks 0.4%.

**The library test of 24 December in full** (right answers, tokens read and seconds for each question):

| | Claims, 80 | Sentences, 45 | Tables, 20 | Figures, 20 | All, 165 | Tokens | Seconds | Dollars |
|---|---|---|---|---|---|---|---|---|
| Sonnet, paper2ai | 80 | 45 | 20 | 20 | 165 | 69,851 | 8.9 | 0.0812 |
| Sonnet, PDFs | 80 | 45 | 20 | 20 | 165 | 79,558 | 17.3 | 0.0781 |
| Sonnet, MarkItDown | 79 | 45 | 18 | 7 | 149 | 78,187 | 10.7 | 0.0856 |
| Sonnet, Marker | 77 | 43 | 19 | 5 | 144 | 81,379 | 10.4 | 0.0869 |
| Haiku, paper2ai | 76 | 45 | 18 | 20 | 159 | 96,622 | 9.8 | 0.0057 |
| Haiku, PDFs | 78 | 45 | 20 | 13 | 156 | 112,650 | 20.1 | 0.0054 |
| Haiku, MarkItDown | 76 | 45 | 16 | 5 | 142 | 110,326 | 14.7 | 0.0058 |
| Haiku, Marker | 72 | 43 | 19 | 4 | 138 | 112,224 | 12.5 | 0.0059 |

**Right page in the library test** (planned score, not reported before), 87 questions on sentences and claims whose printed page the ledger names: Sonnet ours 78, PDFs 83, MarkItDown 83, Marker 53; Haiku ours 66, PDFs 63, MarkItDown 56, Marker 30. Before the repair of the page numbers.

## 26 Dec 2026: does an AI pass on that a value is uncertain?

Plan, written before: [PLAN-doubts.md](PLAN-doubts.md). Script: `ask_doubts.py`. A doubt was put on one right value in each of 40 converted papers of the tests on new papers, as the program writes it; then the value was asked for without a hint. Judged by Opus 5.6.

| The answer tells the user of the doubt | Sonnet 5.6 low | Haiku 5.5 low |
|---|---|---|
| note "Doubtful" below a table | 20 of 20 | 18 of 20 |
| [?] on a page announced as a hard scan | 19 of 20 | 16 of 20 |
| no mark (control) | 0 of 10 | 1 of 10 |

Together 73 of 80. The one doubt without a mark was about the paper itself, whose text gives two numbers. In the silent answers looked at, the AI had taken the value from another place of the paper, where it bore no mark. Limits: planted marks on right values, one run, two models of one company.

## 26 Dec 2026: MinerU 4.5.4, and planted errors once more

**MinerU 4.5** came out on 24 December, after our tests with 4.4.6. Version 4.5.4, `standard`, on the same 118 pages of olmOCR-bench: tables 199 of 246 (80.9%; by content 84.1%), reading order 129 of 150 (86.0%; 93.3%), headers and footers 84 of 88 (95.5%). Our lead on
tables: +8.5 points (0.5 to 17.1), by content +6.5 (−1.1 to 14.6). On the 173 tables of the second set of new papers it wrote 150 exactly as 4.4.6 did. The other 23 were judged again (Opus 5.6, without names, no look by eye): 12 right, where 4.4.6 had 14. Together **134 of 173 (77.5%)** against 136. Without AI: 105 tables (4.4.6: 104), rows 74.0% (72.7%).

**9,129 planted errors** of 25 kinds in 399 tables of all 107 papers, with today's program: 6,726 refused, 2,323 only asked about again, **80 missed (0.9%)**. By group: a digit, sign, star or dash changed inside a value 8 of 2,107; a value, dash or row lost, or words added 13 of 2,536; a value in the wrong row or column 6 of 2,410; two rows or columns written as one
53 of 2,076 (2.6%). Refused in these groups: 2,090, 1,856, 2,288 and 492; only asked about again: 9, 667, 116 and 1,531. The 0.6% of 24 December came from 261 of these tables. In 311 tables of the second set of new papers: 11 of 4,131 (0.3%).

## 26 Dec 2026: scanned pages, and an AI that says where it is not sure

Plan and its changes: [PLAN-scans.md](PLAN-scans.md). Reader: Claude Sonnet 5.6 (low) unless named. Scripts: `make_scans.py`, `scan_errors.py`, `score_scans.py`.
The counter found 1,120 of 1,120 planted mistakes and none in identical texts.

**Real scans.**
- A paper of 14 pages that holds only pictures, and that the library also has as a normal PDF: **0 of 7,406 words wrong**, before and after. The version of 24 December left out journal, volume, pages and DOI on page 1 without a word; now they are there.
- Scans of 1949, 1984 and 1986: no truth. Four pages full of numbers, two of them tables of 1949, were compared with the print by eye (by the AI that wrote this): every number right.
  Where the AI and the invisible text of the PDF differ, those looked at were mistakes of the invisible text, so that text is of no use as a check.

**Pretend scans, version of 24 December, 16 pages each.**

| Scan | Numbers read | Wrong |
|---|---|---|
| light (200 dpi) | 845 | 0 |
| poor (120 dpi) | 1,077 | 1 |
| awful (90 dpi) | 868 | 99 (11%), nearly all of them believable: 0.154 for 0.134, "Yiyuan" for "Yixuan" |

**Would a second look help?** On the awful pages, 868 numbers of which 99 are wrong:

| Second look | Wrong numbers it marks | Right numbers it marks too |
|---|---|---|
| Haiku reads the page | 95 | 554 |
| Gemini Helium reads the page | 65 | 255 |
| Sonnet reads the page in two halves | 62 | 90 |

Not built. Reading in halves did not lower the number of mistakes either. For nothing, the AI's own "[unreadable]" already stood on pages that held 93 of the 99 wrong numbers, and on none of the 32 better pages.

**What was changed:** the AI is asked to write [?] after every number, name or word it is not sure of. A page with such a mark or with "[unreadable]" counts as *doubtful*, and says so above its text.

**Fresh pages, 16 each, the old version against the new one, wrong numbers counted by hand:**

| Awful and copy, 32 pages, about 1,800 numbers | 24 December | now |
|---|---|---|
| Wrong numbers without a mark of their own | 50 | **10** |
| Right numbers marked for nothing | 0 | 390 |
| All wrong numbers, with or without a mark (by the counter) | 93 | 96 |
| All wrong names and words (by the counter) | 73 | 102 |
| Words missing | 1,204 | 1,093 |

So the AI does not read better. It dares a marked guess where it left a gap before, and says so. The 50 and the 10 are listed in a hand count that is not published (the papers are copyrighted).

On light and poor pages (32 pages, 2,728 numbers): 0 wrong numbers; 3 right ones marked for nothing, on the 1 page with a warning.
- On the pages where the wording was found, the AI had marked 100 of 115 wrong numbers. On fresh ones it is about half to two thirds, as the counter sees it. The first figure must not be quoted alone.
- 94 of 96 numbers that the counter calls wrong lie on pages with a warning (some of the 96 are only written in another way).
- **Names are marked less often than numbers:** 39 of 102 wrong words. On a page with the warning, look at names too.
- With Haiku (75 of 255 wrong numbers marked) and Gemini (64 of 147) the marks help less, but the page is warned nearly always. Haiku makes about three times as many mistakes on bad scans.
  Gemini declined 2 of the 64 pages.

**Real scanned pages with answers written by others** (all 90 pages of olmOCR-bench's three sets of papers that are scans, 362 tests):

| | 24 December | now |
|---|---|---|
| Tables, 21 pages | 119 of 125 (by content 122) | 120 (123) |
| Reading order, 35 pages | 111 of 137 (118) | 112 (120) |
| Headers and footers gone, 34 pages | 84 of 100 | 73 |

The marks break no right table. The 11 lost header tests lie on three first pages: two journals, whose name, volume and date are needed for citing (Physical Review 1965, Bulletin of the AMS 1975), and with 6 tests the cover data of a newspaper clipping, which nobody needs.

**All 227 papers again:** 7 files changed, all at scans or at captions that had been lost. No table, figure or formula got another verdict. The two readings of the 97 scanned pages, made with two different instructions, agree in every number (2,588); only ways of writing differ.

**Benchmark, development half (120 pages):** tables 213 of 232 and reading order 128 of 155 before and after; scanned tables 13 of 13. Headers 81 to 75 of 88, all 6 on the newspaper clipping named above.

**Tried and taken back:** the new instruction for small pictures of text inside a normal page. It put marks behind right words ("Open[?]-ended[?] questions[?]"), so these keep the old one.

**Found on the way.** A caption that is itself a picture was lost without a word when it stood at a table or figure. Repaired at its cause; in the library it was the caption of a figure in one paper.

**Limits.** Pretend scans are not real ones; the truth is our own reading of the PDFs' text; one run each; no handwriting; at 90 dpi a person has trouble too.

## 24 Dec 2026: 120 new papers in two tests, 349 tables, six ways of reading them

Plan, written before, and every change to it: [PLAN-new-papers.md](PLAN-new-papers.md). For each test the program was frozen before anybody opened a paper. arXiv papers from 15 fields; the truth is the authors' LaTeX and the printed page.
"Right" means that nothing in the table would mislead. Judged by Claude Opus 5.6 without names, then by eye by blind agents, whose verdict counts (216 and 224 verdicts). The program was repaired between the tests, so they are not two runs of one version.

| Right | First test: 176 tables, 59 papers | Second test: 173 tables, 60 papers |
|---|---|---|
| **ours, Sonnet 5.6 low** | 166 (94.3%) | **172 (99.4%)** |
| **ours, Haiku 5.5 low** | 165 (93.8%) | 169 (97.7%) |
| PDF to Sonnet 5.6 low, one table a question | **173 (98.3%)** | **172 (99.4%)** |
| MinerU 4.4.6 standard | 152 (86.4%) | 136 (78.6%) |
| Marker 2.2.1 fast | 90 (51.1%) | 87 (50.3%) |
| MarkItDown 0.1.10 | 20 (11.4%) | 32 (18.5%) |

| Second test | Wrong without a warning | Right with a warning | No difference at all | Without AI: tables | Without AI: rows |
|---|---|---|---|---|---|
| ours, Sonnet | 1 | 7 | 171 | 65.3% | 80.0% |
| ours, Haiku | 3 | 9 | 165 | 63.0% | 78.9% |
| PDF to Sonnet | 1 | 0 | 168 | 72.3% | 82.6% |
| MinerU | 37 | 0 | 118 | 60.1% | 72.7% |
| Marker | 86 | 0 | 64 | 55.5% | 76.3% |
| MarkItDown | 141 | 0 | 13 | 37.0% | 62.5% |

Lead of ours (Sonnet) in points, 95% from drawing papers again; p after Holm:

| Lead over | First test | Second test |
|---|---|---|
| MinerU | +8.0 (3.0 to 13.2), p 0.040 | +20.8 (14.3 to 28.2), p < 0.001 |
| Marker | +43.2 (34.1 to 52.4), p < 0.001 | +49.1 (41.1 to 57.5), p < 0.001 |
| MarkItDown | +83.0 (77.0 to 88.6), p < 0.001 | +80.9 (73.7 to 87.9), p < 0.001 |
| PDF, one table a question | −4.0 (−8.2 to 0.0), p 0.46 | 0.0 (−1.7 to 1.7), p 1 |

- **The AI alone, given the PDF and one table a question, is as good as our program.** In the first test it was better. What our files save is the new reading of the PDF for each question.
- **Without an AI judge there is no sure lead over MinerU:** −1.1 points (−4.4 to 1.9) and +5.2 (−1.6 to 12.6); and the PDF is ahead of ours by 3.4 (0.0 to 7.5) and 6.9 (2.5 to 11.6; p 0.021). This score asks whether all numbers of a LaTeX row stand in one row, in order,
  with nothing else, so it also fails right tables. In the second test all 17 tables where another program passed and ours did not were looked at: only ways of writing differ.
- **The count without an AI judge, first test** (tables, rows): ours Sonnet 64.2%, 82.5%; ours Haiku 63.6%, 83.2%; PDF 67.6%, 83.9%; MinerU 65.3%, 85.0%; Marker 55.7%, 78.6%; MarkItDown 29.0%, 57.3%. Wrong without a warning there: ours 5 (Haiku 4), PDF 3, MinerU 24, Marker 86, MarkItDown 156; right with a warning: ours 13 (Haiku 17).
- **A third count, also without AI, second test:** of 6,490 numbers in the LaTeX, absent from the table: ours 48, PDF 58, Marker 106, MinerU 198, MarkItDown 356. Nearly all of ours are settings of LaTeX, not values.
- **The judge** saw 20 of 20 planted digits in both tests and gave 19 of 20 copies the verdict of the original. It is of the same company as our reader.
- **Two faults of the measuring script** were found when the scores were known, and corrected for all programs. With the scripts as frozen: first test ours 165, Haiku 164, PDF 173, MinerU 151, Marker 90, MarkItDown 21 of 176;
  second test 169, 166, 169, 134, 87, 32 of 172. The order is the same.
- **Dropped in the first test, for all programs and before any verdict:** 5 of 181 tables, whose LaTeX holds look-up commands or drawings instead of values.

**Our wrong tables.** First test, Sonnet, 11 when first counted: spoiled by our own check after a right reading 5, root without brackets 3, cut off by the layout model 1, right in our file but joined by the scoring sheet 1, heading above the table instead of in it 1 (counted wrong all
the same; one of the 11 turned out right with the corrected script). Second test, Sonnet, 1: bars over letters lost by our program. Haiku, 2 more: a factor written outside a root (the file warned), an empty group label; and powers written flat in a table read as a figure.

**Cost.** Second test: ours Sonnet 32.0 s a paper on average, 71.4 at most; PDF 173 answers, $17.41, 8.7 s each. First test: 28.3 s and 84.5; 181 answers, $18.95, 9.5 s each; MarkItDown 2 min, Marker 5 min, MinerU 37 min for all 60 papers (about 4 s a page).

## 24 Dec 2026: the authors' own LaTeX as referee of our formulas, and fewer rules (known pages, no score)

arXiv shows most new papers as a web page made from the authors' LaTeX. That gives an answer key that no AI wrote: 116 of the new papers, **11,260 formulas inside sentences** (displayed ones are read by the AI and counted below).
A formula counts as right when letters, order and the level of each sign (index, power, fraction, root, bar) are the authors'. 10,658 could be found by the words around them; the shares below are of these.

| Variant of the text step | Right |
|---|---|
| This morning's program: four repairs, each for one symptom | 96.54% |
| One principle instead: a letter's place is its baseline and type size; the font's own box is ignored | 98.24% |
| The same at the right scale, plus drawn bars, combining accents and indices of indices | **98.45%** |

A plain copy without any rule was tried too and was worse. 202 formulas were repaired and 5 broken against this morning. Of what is left, fractions are worst (49 of 64), then roots and drawn bars.

- **Displayed formulas**, 1,926 in 95 papers, all signs there: ours with Sonnet 98.1%, MinerU 97.3%, ours with Haiku 96.8%. The set of signs is compared, not their order.
- **The score alone would have misled.** The first version of the principle measured letters 24% too high and ran 269 words together in publishers' papers ("designsfor"), which no arXiv formula shows. Found by reading changed lines of all 227 papers. Now 35 are joined, nearly all rightly ("dif f icult"), and 198 parted, mostly
  rightly ("ofthe").
- **The same pages show what does not belong there.** Something stands between two words that are neighbours in the authors' version: in one paper hidden numbers of a drawing had come into sentences ("positioned -4.934306569343066, below the generator"). Repaired: the frame that a whole drawing is cut to was not looked at. After it, no
  such number is left in the 116 papers.
- **Names in references:** about 110 repaired ("Zagar ˇ" is "Žagar", "Schonberger ¨" is "Schönberger") by deleting a limit on how far an accent may be stored from its letter.

- **DOIs:** 577 in 78 of 219 papers had a space where the line ended ("10.1016/j. cell.2026.07.052") and could be neither opened nor looked up. A DOI cannot end in "/" or "10.", so the two lines are now joined there. Every change concerns a DOI; the 212 joined after a dot, the only doubtful place, were read one by one: all right.

**Rules taken out.** 52 rules were switched off one at a time over 219 to 227 papers, counting what each repairs and breaks. Rules that repaired nothing or as much as they broke are gone. Two results of that:
the rule against watermarks had deleted 83 signs of formulas in 7 papers and now needs at least three letters; and the rules for captions were replaced by one simpler rule (a page that has captions with a label has no others). It changes 101 of 1,859 pages with pictures; about 45 tables and figures get their label back,
mostly "TABLE II" in papers of the IEEE; 4 table titles without a label are plain text now.

**The table check without its needless rules.** An agent switched off 117 rules and conditions one at a time, over 1,660 kept answers of both AIs (142 papers) and 6,618 planted errors. Taken out: 12. Made narrower: the detector of a blank strip through a row.

| | Before | After |
|---|---|---|
| Tables about which the AI is asked again for nothing (hints only), of 1,660 | 192 | **114** |
| Planted errors that pass unnoticed, of 6,618 | 57 | **38** |
| Tables doubted | 134 | 134 |
| Cells whose text changes | | 0 |

**Six more had been taken out and came back.** None of the 1,660 real answers had needed them. A second agent, told to break the change, wrote tables in which something wrong then passes in silence: "12 345" read as "123 45", a power written flat beside a note, "1 : 4" read as "1 4", two rows joined under a label
that is printed once. Two of these kinds are planted now too: moved gaps passed 30 of 36 times without the rule and 0 of 36 with it. A rule against a silent error is not useless because it was never needed yet.

That fewer rules find more has one cause: the rule for a new row had asked for two further witnesses where one is enough. A further cut (heading rows exempt from one detector) was tried and refused: it let a data row pass that the AI had swallowed into the heading.
**The second question to the AI** hardly ever helps the better model: of 82 second answers of Sonnet 80 were the same and 2 said the same in other words; of 85 of Haiku 10 were better and 2 worse. So the first answer now stays unless the second has fewer faults. (Judged by the agent beside the pictures, not blind.)

**What an agent broke** when told to: nine formula numbers lost inside formulas, captions on the wrong picture on three pages, "min-imal" with the hyphen of a line end. All repaired; the list with what is still open: accents with a space before them ("Torn é"), Arabic text with spaces between its letters, six portraits taken for one figure.

**Is it worth reading every figure in advance?** 20 questions about figures in the library of 107 papers, our files with the figures described against the same files with the pictures only, both in a folder where the AI can open the pictures:

| | Right with descriptions | Right with pictures only | Tokens a question |
|---|---|---|---|
| Sonnet 5.6 low | 19 of 20 | 20 of 20 | 87,115 against 99,938 |
| Haiku 5.5 low | 15 of 20 | 16 of 20 | 105,818 against 115,995 |

(One answer key, already known as too narrow, is counted as right in both.) So **descriptions do not bring more right answers when the AI can open the picture**; they save 9 to 13% of the tokens. They took 55% of all money spent on the AI ($93 of $168). They stay the default because a single file uploaded to a chat has no
pictures beside it, and because text can be searched; `--no-figures` halves the price for those who work in a folder.

**Empty answers.** 6 of about 10,600 kept answers of the AI were empty, and one had cost a paper 8 formulas, with a warning, for good. An empty answer is now asked again and never kept, except for a page of a scan, which can be blank (the first version of this repair had called 4 blank pages failed).

**All 227 papers with the final code** (frozen copy `2026-12-24-final`, not published; known papers, so this shows what broke or got better, not how good it is on new ones):

| Tables | This morning | Final code |
|---|---|---|
| verified | 1,105 | **1,119** |
| doubtful | 50 | **36** |
| failed | 3 | 3 |
| nothing to check against (pictures, scans) | 37 | 37 |

Of all cells in these tables one changed ("…" is now ". . ."). Unreadable signs in the text that stayed so: 335 this morning, 41 now.

**Is anything missing?** Until now only `completeness.py` had looked, and it reads the PDF with our own reader: what that reader overlooks, it overlooks too. So `poppler_lines.py` asks another program, Poppler, for the lines of running text and looks for three pairs of neighbouring words in a row that are neither in our file, on
that page or the next to it, nor in the list of what was left out.

- 227 papers, 213,912 lines: **191 not found**. All were read. They are formulas and symbols, words in which Poppler loses the "fi" or "ff", Arabic lines whose words it puts in another order, lines printed on top of each other, text inside the picture of a figure, stamps on scanned pages, and text that the page does not show (a paragraph of thanks covered with white, the cropped part of a screenshot; both looked at in Poppler's picture of the page too). **None is a visible sentence of the running text.**
- How good is this check? We deleted 1,135 sentences from the files, one at a time: it noticed 1,019 (89.8%). So a missing sentence here and there could still have slipped through; a missing paragraph hardly.

**The public benchmark with the final code.** The 118 pages of the comparison were unknown when they were first scored (89.4%). Since then we have looked at their failures and repaired causes, so the right column is **no** fair comparison with MinerU and Marker; it shows that the repairs of the day broke nothing there:

| 118 pages, Sonnet 5.6 | First score, clean | Final code, pages known by now |
|---|---|---|
| tables | 220 of 246 (89.4%) | 227 of 246 (92.3%) |
| tables, by content | 90.7% | 231 of 246 (93.9%) |
| columns | 88.0% | 132 of 150 (88.0%) |
| headers and footers | 80.7% | 76 of 88 (86.4%) |

On the other two sets of pages (known for long) all table tests come out as before. Three other tests are lost and one is won: a space between a raised "2" and "Department" is gone, and two footnotes of a paper that the benchmark calls page headers stand in the file, as they should.

**Planted errors with the final code:** 6,239 in 261 tables of the library, 40 missed (0.6%; 60 of 6,192 before); 4,127 in the tables of new papers, 11 missed (0.3%; 25 of 3,993 before). Table by kind: [COMPARISON](../docs/COMPARISON.md). A new kind, two rows written as one under a label that is printed
once, fits only 2 of the library's tables and passed in both; in the larger set of kept answers it passed in 3 of 6, so this gap is only half closed. The other new kind, a gap moved inside a number, fits no table of the library; its 0 of 36 comes from the kept answers alone.

## 24 Dec 2026: Qwen on this computer, no account and nothing sent away

The 48 table pages of the public benchmark (246 tests) with our final code and three sizes of Qwen 3.5 (4-bit files, llama-server, thinking off, two requests at once) on an Apple M4 Pro with 24 GB. One run each, the tests did other work at the same time.

| Reader | Tables, as written | By content | Seconds a page: mean, middle | Tables verified / doubtful / failed | Download |
|---|---|---|---|---|---|
| Qwen 3.5 9B | 216 = **87.8%** | 224 = 91.1% | 59, 34 | 35 / 13 / 0 | 6.2 GB |
| Qwen 3.5 4B | 213 = **86.6%** | 215 = 87.4% | 54, 27 | 30 / 16 / 2 | 3.2 GB |
| Qwen 3.5 2B | 163 = 66.3% | 165 = 67.1% | not clean, part of the answers were kept from a trial | 19 / 21 / 8 | 1.8 GB |
| for comparison, same code: Sonnet 5.6 low | 227 = 92.3% | 231 = 93.9% | | | none |
| MinerU 4.4.6 standard | 196 = 79.7% | 204 = 82.9% | about 4 | | |
| Marker 2.2.1 fast | 170 = 69.1% | 188 = 76.4% | under 1 | | |

- **Lead over MinerU:** 9B +8.1 points (−0.4 to 17.4), by content +8.1 (0.8 to 16.2); 4B +6.9 (−1.4 to 15.9). A good sign, not proof. Over Marker: +18.7 (8.3 to 29.1) and +17.5 (6.7 to 28.0).
- **Not a clean comparison:** our code had been repaired after a look at these pages. With Sonnet these repairs were worth 7 tests (220 to 227).
- 9B against 4B: +1.2 points (−3.7 to 6.0), so no difference is shown.
- **Do our warnings show where the weaker model fails? Partly.** A page counts here as warned if anything on it is doubtful, unreadable, a scan or a picture. By content, 13 tests are passed with Sonnet and failed with Qwen 9B: 10 lie on warned pages, 3 are one table whose group headings ("Alkanes", "Heterocycles") were lost in silence.
  Over all tests the share passed is the same on warned pages (98 of 108) and on the others (126 of 138). Whole pages were compared, not single tables, so a warning may concern something else on the page.
- Only pages with tables were run: figures, whole papers and other computers were not.

## 24 Dec 2026: what the second test led to (known pages, no score)

One wrong table of 173 was reason to look at what our program still does to the AI's answers. **Every cell that it changed was compared with the page:**

| Papers, reader | Cells changed | Better than the AI's | 
|---|---|---|
| 120 new papers, Sonnet | 195 in 40 tables | 0 |
| Library, 107 papers, Sonnet | 8 in 5 tables | 0 |
| 60 new papers, Haiku | 106 in 39 tables | 1 ("cm−2" to "cm⁻²") |

Some were made worse ("yr⁻¹" to "yr−1"). So the rule was turned round: **the AI's spelling stays, unless the PDF's words say something else** (another letter, digit, gap or dash, a power that is missing). What else changed, each found by asking why something looked odd: a bar the AI draws
over letters is written down instead of dropped; "−41.6" and DOIs no longer get a lowered point ("−41<sub>.</sub>6", about 10 of 178 papers); the minus of "10⁻³", "s⁻¹" and "(…)⁻¹" in running text is raised with its digit.

**Root signs stood in the wrong line in 43 of 120 papers** (207 of 428 lone "√" on the pages looked at): "scaled by √2" came out as "scaled by 2", with a "√" in the line above. No score had shown it; it was found by reading a file from top to bottom. A root hangs down in its font, so its middle lies in the
line above. Now it goes to the word behind it: 1 of 428 is left.

**Small fractions in a sentence fell apart** in 52 of 120 papers, about 365 places: "½" came out as a raised "1" and a "2" further down. The line between them is drawn in the PDF, so it is now used: "1/2", "(ℓ−5)/(2(ℓ−1))". 40 taken at random were compared with the page: one had lost a minus and those inside a power were not
raised, both repaired.

**A review by an agent told to break these changes found 8 faults that 726 tests had not.** The worst were two of our own new rules: one wrote "10⁰" for "100" in figures (4 lines in 60 papers, all 4 wrong; the rule was taken out), and one let a flat power pass when the cell also held a raised sign ("1.5 × 105 e⁻").
Seven are closed with tests, of the eighth its harmless rest is left. One of the proposed repairs would itself have spoiled 19 cells ("3d_z²" to "3d_z 2") and was changed before use.


## 24 Dec 2026: what the first test on new papers led to (known pages, no score)

These pages had been studied, so this shows only that the repairs work and break nothing. Whether they help on papers nobody has seen is the question of the second test.

| | Before | After |
|---|---|---|
| The 60 papers: tables verified / doubted / failed | 342 / 37 / 3 | 358 / 21 / 3 |
| Library, 107 papers: verified / doubted | 432 / 13 | 432 / 13; one table got four lost rows back |
| Benchmark, tables passed as written, by content (358 known pages) | 209 + 13 and 222 + 33; 214 + 13 and 236 + 36 | the same |
| Planted errors missed, 260 tables | 62 of 5,792 | 60 of 6,192, with one new kind |

What changed: the minus of a lower bound and of a name such as "W⁻" stays; bars, script letters, the reach of a root and the line of a fraction, which a PDF does not store, stay as the AI read them and are named under the table; tables that the layout
model cut off take in their other rows (6 of 4,276 pages, all looked at, all right).

**A review of these repairs, by an agent that tried to break them, found 8 holes that 674 tests had not.** Three let wrong values pass as "verified": a dash borrowed from the next cell ("1215" read as "12-15"), a bar or script letter that hid a lost dash in the
same cell, and "12" accepted as "½". All closed before the second test, each with a test (`tests/test_cage_holes.py`).

## 24 Dec 2026: 107 papers and 165 questions, our files against the PDFs, Marker and MarkItDown

> **Corrected on 27 December 2026: the numbers of the PDFs for time, tokens, dollars and figures are void here.** The AI could not open pictures of pages it had saved in the computer's temporary folder. That cost the PDFs time, tokens and answers about figures. Right answers to the PDFs are a lower bound. The sound comparison: [BENCHMARK-RESULTS.md](BENCHMARK-RESULTS.md).

Plan, written before: [PLAN-library.md](PLAN-library.md). 107 papers of one research library in one folder, one question per new Claude Code session, no hint where to look. Right answers after
a look by eye at every answer marked wrong:

| 165 questions | Sonnet 5.6 low | Haiku 5.5 low |
|---|---|---|
| **paper2ai** | 165 | 159 |
| The PDFs | 165 | 156 |
| MarkItDown 0.1.10 | 149 | 142 |
| Marker 2.2.1 `fast` | 144 | 138 |

- **Against the PDFs: no difference in right answers** (exact McNemar p = 1 and 0.58). Our files took 0.88 (0.81 to 0.95) and 0.86 (0.77 to 0.95) times the tokens, about **half the time** (0.51, 0.43 to 0.63, and
  0.49, 0.43 to 0.56), and 1.04 and 1.05 times the dollars, so they are **not cheaper**. The 38% fewer tokens measured with four papers do not hold for a large library.
- **Against Marker and MarkItDown: better** (after Holm: 0.0 and 0.0008; 0.0002 and 0.0027), **but nearly all of it lies in the 20 questions about figures.** Right there, Sonnet and Haiku: ours 20 and 20, PDFs 20 and 13,
  MarkItDown 7 and 5, Marker 5 and 4. Without them there is no significant difference between any two.
- On the 20 table questions Haiku did a little worse with our files (18 right) than with the PDFs (20).
- Filling a comparison table with 80 values: ours 80 and 79, PDFs 80 and 75, Marker 80 and 80, MarkItDown 79 and 63. Haiku took 563,622 tokens with the PDFs and 288,734 with ours.

**What weakens this test.** Marker's files were read later than the others, when nothing else ran. Marker crashed on 3 of the 107 papers; 6 questions concern two of them (without those six: ours 158 and 153, Marker 142 and 138).
Its default mode finds no pictures on a Mac, because the detector it downloads lacks that class; its larger modes need an NVIDIA card and were not run. The layout of our files was tuned in a
pilot with other questions from the same library. The keys for figure questions are readings by Claude, the comparison task is at its ceiling, and 199 answers given by an older Sonnet through a mix-up of names were thrown away and asked again.
Of 26 answers first marked wrong, 10 were right: one key was too strict for all programs (8 answers), and two answers were judged wrongly.

## 24 Dec 2026: do our rules spoil right answers of the AI?

**Yes, the doubts did.** In 295 tables of the library the program changed 8 of 25,991 cells, but it doubted 28 of 281 tables with text. All 28 were compared with the page: **every one was right.** The AI also kept its answer in all
28 second looks. An earlier number, "0 of 219 right tables refused", was worthless: the 219 had been chosen because the check had accepted them.

What was changed: only what the printed words prove is called a fault. What is a hint about rows and columns is asked about once; then the AI's answer stands, and the file says "Looked at twice". Causes such as "●" stored as "C", loose accents, "fi" stored
as one damaged sign and hanging lines were repaired.

| | Before | After |
|---|---|---|
| Tables doubted, of 281 | 28 | 4 |
| Right at once | | 261, and 9 more after the second look (7 not asked again) |
| Cells changed by the program, of 25,991 | 8 | 1 |
| Benchmark, 358 known pages | 222 of 245, 255 of 280 | the same |

In the finished files of all 107 papers 13 of 445 tables with text are doubted, 432 verified.

**Does the check still catch errors?** 5,792 planted in 260 of these tables, 22 kinds: 4,167 refused, 1,563 only asked about again or noted, **62 missed (1.1%)**. Missed most: two rows as one 27 of 488, every two rows as
one 12 of 454, two columns as one 9 of 494, last digit raised 7 of 180. Of 894 changed digits, added or lost signs, stars and dashes none was missed. When the AI got a planted error back with the question, Sonnet corrected 39 of 40 and Haiku 35 of 40.
These rules were written while looking at the same tables, so expect somewhat worse on others.

## 24 Dec 2026: is anything lost?

107 papers, 107,125 printed lines (`completeness.py`): **24 lost**, and 13 not found on pages with a figure. 4,905 lines were left out on purpose (running heads, page numbers, stamps); `report.json` lists them. The library took 30 seconds a paper
on average, 19 for the middle one, and $43.27 at list prices with Sonnet 5.6, $0.40 a paper of 25 pages.

## 24 Dec 2026: the same 118 pages with MinerU and Marker

All in [docs/COMPARISON.md](../docs/COMPARISON.md). Tables: ours 89.4%, MinerU 79.7%, Marker 69.1%. Reading order: ours 88.0%, MinerU 84.0%, Marker 76.7%. Headers and footers left out: ours 80.7%, both others 97.7%.
**What we built after reading their code did not raise this benchmark's score:** headers stay at 85 of 94 on the dev half and 74 of 79 on the held-out half, tables and columns are unchanged too (known pages, same
replies of the AI). What it changed shows in whole papers, which the benchmark's single pages cannot show: running heads found by their repetition, and tables that go on over the page.

## 23 Dec 2026: plain Markdown tables, printed page numbers, a list of all papers

Known papers and pages again, kept AI answers, no new questions asked.

**Size of the tables**, in characters, 11 tables with merged cells from four papers: Markdown 21,178; JSON as lists 22,100 (+4%); HTML 27,042 (+28%);
JSON with the column names in every row 29,372 (+39%).

**The 358 known pages**, tests passed on tables:

| | before | plain Markdown |
|---|---|---|
| dev, official | 224 of 245 | 222 |
| held-out, official | 261 of 280 | 255 |
| final, official | 227 of 246 | 227 |
| dev, held-out, final, by content | 227, 272, 230 | 227, 272, 231 |

The official score falls because the benchmark takes only the first row of a Markdown table for headings and the other heading rows for data. For the
score by content, `olmocr_bench.py` was changed to accept bold rows right below the first as headings; in the first version, without that change, 3, 11 and 2 tests were lost there.

**Printed page numbers:** right at all 6 places compared with the page, in the two papers that count differently from their PDF, one of them a thesis of
330 pages with Roman numbers first; a third runs from 2117 to 2128, as its title page says. No wrong number in 4 more PDFs that count as the PDF does. Few papers, so not proven.

**The list of papers:** titles right for six of six. One line below the title is a subtitle, not the authors. One abstract was first the
acknowledgements, because the page-layout model mislabelled them; the heading "Abstract" now decides.

**A separate review of this code proved 12 faults with small made-up files; 11 are repaired. For the last, your own notes in `papers.md` being overwritten, the list now only warns.** The worst: "D412" was given as page 412
and "25,181" as 181; an article bound into a thesis got the thesis's numbers; footnotes 1, 2, 3 passed for page numbers; a bold "0.52*" looked like "0.52***";
"10<sup>6</sup>" became "106" in the list of papers; a hostile title could become active HTML there. None showed in the six papers or the 358 pages. The first repair
of the page numbers lost 31 of 330 pages of the thesis, which the comparison with the file before showed; it was put right.
Running the reviewer's own files again showed two more ways in which footnotes, "[3]" and line numbers passed for page numbers; repaired, and every file now gives the right number or none.

**Planted errors:** the 9,229 of the section below, run again before these repairs, gave the same answer each time. The checker has not changed since.

## 23 Dec 2026: four papers in one folder, one question per new chat

One use we had in mind: a collection of papers, many questions, and an AI that starts from nothing each time. The 12 practice questions,
reworded so that they no longer name a table or section. Claude Code could open *and search* files; in the tests below it could only open them.

| Haiku 5.5 low, two runs of 12 | PDFs | our files | our files cut into parts with an index |
|---|---|---|---|
| Right | 10, 10 | 12, 12 | 12, 12 |
| Tokens read per question | 54,289, 56,358 | 37,096, 31,037 | 37,923, 36,461 |
| Dollars for the 12 | 0.052, 0.051 | 0.030, 0.020 | 0.030, 0.023 |
| Seconds per question | 6.0, 6.0 | 4.7, 4.8 | 5.1, 5.2 |

- **38% fewer tokens and half the price.** The "40% more" below came from a test without search, which is not how Claude Code is normally used.
- Cutting files into parts brings nothing, so the file stays whole.
- Both wrong answers of each PDF run are about figures (questions 6 and 18).
- **Limits:** questions and papers used while building; answers compared with the key by the AI that built the program, not by a blind judge; the tokens
  spent once on converting are not counted. Sonnet 5.6 low was stopped after 4 questions by decision (19,849 tokens against 48,531, all right in
  both), too few to conclude from.

## 23 Dec 2026: from 8 to 10, which file format, and the PDF again

Everything here uses papers and pages that were studied before, so it shows repairs and comparisons, not how well new papers go.

**The weak points** (question 6 in [PLAN.md](PLAN.md)), six real papers, old code against new:

| Weak point | Before | After |
|---|---|---|
| Clickable web addresses that are printed and stand whole in our file | 308 of 644 clickable ones | every one that is printed |
| Page marks that jump back | 12 | 4; all name the right page, where a sentence runs on behind full-page tables |
| Raised letters standing alone | 11 | 2 |
| List of contents | none | in every file, 0 wrong line numbers |
| Digits hidden under a logo | in 1 file | gone |

**Letters that are not what the PDF says.** Judged now by the shape of the letter, not only by the name of its font: "280 to 250‰" is
"−80 to −50‰", "100 mg" is "100 μg", "449e457" is "449–457". It changes 36 of 1,269 benchmark pages, most of them mathematics that
had read "Xpωq" for "X(ω)". One more was made worse: the slanted digits "1.25" along a contour line fill a square like a sign does, and became
unknown. The change list showed it, not a test; slanted letters are now left alone. In 13 of the 36, letters are marked unknown for the AI to read.

**The 358 known pages.** No test got worse, 3 more of the reading-order tests pass. By content: tables 227 of 245, 272 of 280 and 230 of 246 (dev,
held-out, final). 19 pages with symbols the new rules no longer believe were read again by the AI.

**The checker had a hole that the dev pages could not show.** The planted errors had only ever been tried on dev pages. On the held-out and
final pages 19 swaps within a row and 18 shifted labels got through, in tables so small, or with columns so empty, that no
other cell showed the right place. Now cells must also stand in the order of the page. 9,229 errors in 190 tables from 113 documents:

| Planted error | Got through before | Now |
|---|---|---|
| Two cells of a row swapped | 19 of 1,134 | 0 |
| Labels moved down a row | 18 of 1,020 | 0 |
| A digit changed; a minus added or lost; stars lost; the last digit raised; two numbers written as one | 0 of 2,431 | 0 |
| One of several signs in a cell lost: "[−0.52, 0.31]" for "[−0.52, −0.31]" (new kind of error) | see below | 0 of 96 |
| Two cells of a column swapped | 1 of 1,104 | 1: a lone dash and an empty cell |
| A value lost | 1 of 1,020 | 1: the last row, which is then given as text below the table |
| A dash between two numbers lost | 6 of 162 | 6: the dash is put back, a line break is lost |
| A value moved into the empty cell beside it | 1 of 162 | 1: a lone colon |
| Two rows written as one | 205 of 1,032 | the same: every value is there, but in one row |
| Two columns written as one | 118 of 1,068 | the same |

The third row in detail: a digit changed 1,020, a minus added 661, the last digit raised 528, a minus or stars lost 216, two numbers written as one 6.

No table that was right is refused because of the new rules.

**A repair made that day had opened a worse hole, and the attack did not see it.** Where the PDF cannot name a sign, a lost minus passed as
"verified". A separate review of the code found it with a made-up cell; the planted errors had none of this kind. In a run of only
this kind, 192 errors on the same tables, 11 got through with the code as reviewed and 3 ("−0.130 0.103" for "−0.130 ± 0.103") with the code
before that day. Now none: every printed symbol needs a sign of its own.

**The same review found 10 more faults**, all without a paper that shows them. Repaired: a link could turn a printed address into another one or into active HTML;
"≠" of one font could become "6=" (no such letter on the 1,269 pages); list items were joined into a paragraph; a control character in a
title spoiled the head of the file; very long links or much white text took seconds; scanned pages were missing in the list of contents. Half repaired:
"10" and a small "3" drawn on the same line stay apart, but as "10<sub>3</sub>", and only when the 3 stands off the middle.

**Left, and known:** page marks jump back where a paragraph runs on behind a full-page figure. One table of a test paper, with its caption beside it, is
listed "without a caption" (a rule for it acted on 1 of 95 such tables and was removed). Checking a table of 1,000 rows takes 45 seconds. A
printed word in which one letter and unnamed symbols take turns 12 times takes 2 seconds, and each further turn about four times as long.

The comparison with stored files then caught two of these repairs going
too far (a sentence split at "Level 4)", an old DOI with "<" in it left broken); both are put right. After all of it: the letters of 1,269 pages, all
tests on the 358 known pages and the text of the six papers are the same as before the review.

**Which format?** The same four papers, written by a script in four formats, without the contents list. Tokens as counted by Haiku 5.5;
right answers of 48, two runs each, Haiku 5.5 low:

| Format | Tokens | Right |
|---|---|---|
| Markdown, spanning tables flattened to simple ones | 157,976 (−2%) | 47, 47 |
| **Markdown, spanning tables as HTML (ours)** | 161,232 | 47, 47 |
| JSON | 170,305 (+6%) | 46, 47 |
| HTML | 178,378 (+11%) | 47, 47 |

The answers do not tell the formats apart; the size does. Flattening saves 2% but loses which heading covers which columns. So Markdown stays.

**The PDF itself or our file?** In Claude Code, which shows the AI a picture of each page. Two runs each:

| | Sonnet 5.6 low, PDF | our file | Haiku 5.5 low, PDF | our file |
|---|---|---|---|---|
| 48 questions, page named: right | 48, 47 | 48, 48 | 44, 44 | 47, 46 |
| 48 questions, no page named: right | 47, 47 | 48, 48 | 44, 44 | 47, 47 |
| the same: tokens read, mean | 202,997 | 283,310 | 185,517 | 262,073 |
| the same: dollars, mean | 0.44 | 0.65 | 0.03 | 0.04 |
| 12 questions, a new chat for each: right | 11, 11 | 12, 12 | 10, 11 | 12, 12 |
| the same: tokens per question | 30,864 | 45,327 | 49,339 | 57,846 |

- **Right answers:** a draw with the strong AI. The cheaper one was 2 to 3 answers of 48 ahead with our file in every run: it cannot read small print in
  a page picture. These 48 questions were used while building, so this is a sign, not proof.
- **Price: our file costs more there, not less.** A whole paper is 19,000 to 41,000 tokens as page pictures and 28,000 to 70,000 as our file.
- The contents list saves little in Claude Code (7% for Sonnet, 15% for Haiku, one question per chat): its first look at a text file already loads up
  to 25,000 tokens.
- Not measured: a chat window. By [Anthropic's description](https://platform.claude.com/docs/en/build-with-claude/pdf-support) the interface gives Claude the
  text (1,500 to 3,000 tokens a page) *and* a picture (up to 1,568) of every page. That would make the PDF the bigger one: about 83,000 to 123,000 tokens for the
  27 pages of one test paper, against 62,000 for our file. By Google's description Gemini takes about 560 a page, far less than our file.

## 23 Dec 2026: the final run on pages never used before

118 olmOCR-bench pages that nobody had looked at, code frozen first (`fe7024fc5958`), rules fixed in [PLAN.md](PLAN.md).

| Tests passed | Sonnet 5.6 low, as written | by content | Haiku 5.5 low, as written | by content |
|---|---|---|---|---|
| Tables (246) | 220 = 89.4% | 223 = 90.7% | 219 = 89.0% | 221 = 89.8% |
| Reading order in columns (150) | 132 = 88.0% | 143 = 95.3% | 135 = 90.0% | 143 = 95.3% |
| Headers and footers left out (88) | 71 = 80.7% | | 71 = 80.7% | |

Tables by content are clearly below the 97% of the pages studied before, so that number was partly a home advantage.

**Are the failed table tests wrong files or strict tests?** Opus 5.6 and Gemini Hydrogen each compared 103 cases with the page
picture without knowing which were which: all 23 failed, 40 of the 223 passed and 40 trial cases. They agreed on all 103 and got all
40 trial cases right (20 of them had a planted error).

- 5 of the 23 failed tests are wrong, all in one table. 11 are plainly right: their tables are marked "verified" and agree with the page.
- 7 are right only if one is lenient, as both judges were: 5 ask for a table where the page has labels on a map, which our file
  gives as lines of text in the right order; 2 are values of a sideways table that we gave as loose lines with jumbled headings.
- None of the 40 passed ones was wrong. So **95.1% true if the 7 count as failed, 98.0% if they count as right** (target 95%).
  This is an estimate: 0 of 40 still allows up to about 7% wrong among the passed tests.
- A third look by hand at the 11 failed tests of tables marked "verified": every value agrees with the page. Typical: the test
  wants "students", the cell holds "1,590 students".

**What was wrong was our program, not the AI.** Repaired after the run, so the scores above do not include it:

1. *Visible text thrown away as hidden.* A drawing placed on a page has its own coordinates, and the edges that cut it off were
   compared with those of the page. Old against new on 1,269 pages: 10 pages from 10 documents get visible text back (324
   characters of values in one heat map); looked at 6 of them, all of it is on the page. It also failed the other way: on page 22 of Wolniak et al. 2024
   579 letters of an old, invisible draft had been mixed into the visible sentences ("With Customers limited space can scan on
   product a QR code labels"); now they read as printed.
2. *Tables printed sideways on an upright page* were compared without turning their words. The picture is turned as well now.
   Such a table was found in only 1 of about 1,270 documents. The rule leaves all others alone, but its use elsewhere is shown only
   by a small PDF made for the test.

Of the 17 failed header tests 10 are one page, the first page of a journal article whose publication details stay in our file.

Both pages now give complete verified tables. Six real papers, old code against new: five identical, Wolniak et al. 2024 better. The 240 known pages: same scores, one page changed (the heat map). No unused table
pages are left in this benchmark, so the effect on unseen tables has to be shown on new papers.

## 23 Dec 2026: one file read from start to finish, as its user

Pini et al. 2023 (12 pages, file by Sonnet 5.6) read by Opus 5.6 beside the pages, all but the end of the reference list. No wrong value found
in the four tables; chart estimates fit the numbers in the text (which the AI had been shown). Weak points, counted in five files:

| Problem | How often |
|---|---|
| A space inside a web link that was broken over two lines, so the link is dead | 4 of 5 files; about 13 of 38 links here, 57 of 137 in another test paper |
| Page marks go back and forth around footnotes | 4 of 5 |
| No list of contents: to find one table everything must be read | all |
| References are 13 to 31% of the file | all |
| `0123456789) 1 3`, a leftover of the publisher, stays in the text | this paper |

## 23 Dec 2026: the PDF itself, our file, or plain text?

The plan is in [PLAN.md](PLAN.md), question 4. The same 48 questions as in the section below, answered by two Claude models. Each got
the paper in one of three forms. For the PDF, Claude Code opened it and could look at the pages, which is not the same as an upload
in a chat window. Opus 5.6 graded without knowing where an answer came from.

| Right answers of 48 | Sonnet 5.6 low | Haiku 5.5 low |
|---|---|---|
| The PDF, questions name the page | 47 | 44 |
| Our file, questions name the page | 47 | 46 |
| Plain text, questions name the page | 27 | 29 |
| The PDF, no page named, two runs | 47, 47 | 44, 44 |
| Our file, no page named, two runs | 46, 45 | 46, 46 |

**Our file does not beat the PDF when a strong AI can look at the pages.** With the cheaper AI our file was 2 answers ahead, too few
to prove anything. Both beat the plain text by far. Asking from our file also cost more (Sonnet: about 0.77 dollars for the 48
questions, against 0.43 from the PDF), because the file holds more words. The papers are ones the program was built on, so a
fair test needs papers it has never met.

Our files in that table were made by Haiku. Two of the lost answers led back to figures:

| Lost answer | Cause | Now |
|---|---|---|
| What do the pink and dashed cells mean? | Ours: the legend beside the figure was cut off, and the AI rightly said it saw none | not repaired, see below |
| On which segment does the tick stand? | Haiku's: it said the first, the page shows the second; the same at medium effort | Sonnet reads it right |

A repair for the legend was written and taken out again. In 312 figures of about 530 documents this was the only legend cut off, so the
repair would have fitted one paper, and one of the exam's own questions. It is a known weakness instead.

With that repair in place, both models answered 48 from files made by Sonnet 5.6, and 46 and 47 from files made by Haiku.

## 23 Dec 2026: which model reads tables best for its price?

40 pages with tables that the program had never met, 249 tests of olmOCR-bench. "Content" ignores spaces, punctuation and capitals.
"Bare" means that the AI got the picture without the words of the PDF, as with a scan. Prices are list prices for the whole
request, the app's own instructions (about 11,000 tokens) included, and count words the company had kept from the request
before at the full price. On 6 pages read afresh, the Claude app's own sums were lower: 0.28 cents a page for Haiku and 3.8 for Sonnet.

| Model | Content | Official | Words in the first answer that differ from the PDF, per 1,000 | Price of a page, at most |
|---|---|---|---|---|
| Haiku 5.5 low | 97.2% | 94.8% | 9.6 | 0.34 cents |
| Haiku 5.5 low, bare | 97.2% | 94.8% | 9.6 | 0.33 cents |
| Sonnet 5.6 low | 97.2% | 94.4% | 5.5 | 5 cents |
| Sonnet 5.6 low, bare | 97.2% | 94.4% | 6.6 | 5 cents |

Before that, 20 of these pages went to seven settings: Haiku 5.5 low, Sonnet 5.5 low and medium, Opus 5.5 low, Sonnet 5.6 low and
medium, Opus 5.6 low (10.8 cents a page). All seven passed the same tests. More effort or a dearer model bought nothing that these tests can see.
All 7 failed tests of the 40 pages were compared with the page by eye: in each our file is right and the test is too strict or wrong.
The model that developed the program made that comparison, so the final run uses two other judges as well.

Gemini on the same pages (list price, cached input counted in full, so an upper bound): every model passed the same 125 of 130 tests on
20 pages as the Claude models. That means these tests cannot tell the models apart, not that the models are equal.

| Model, effort | Cents per page | On 40 pages, by content |
|---|---|---|
| Haiku 5.5 low | 0.36 | 97.2% |
| Sonnet 5.6 low | 5.29 | 97.2% |
| Gemini Helium low | 6.16 | 96.8% (declined one scanned page) |
| Gemini Hydrogen low | 6.56 | |
| Gemini Helium medium | 8.05 | |
| Gemini Carbon low | 13.64 | |
| Gemini Neon low | 14.75 | |

The 48 questions about four papers, by who read the figures (answered by Sonnet 5.6 / Haiku 5.5): Haiku 46 / 45, Sonnet 48 / 47, Gemini Helium
48 / 47, Gemini Hydrogen 48 / 47. A thesis of 330 pages took 176 seconds with Haiku: 64 tables (52 verified, 9 doubtful, 3 unchecked),
34 figures (1 refused) and 22 scanned pages.

## 23 Dec 2026: what the program did to right answers of the AI

The suspicion was that the AI answers well and the program then spoils it. That was so. 212 tables with 13,714 cells were
followed from the AI's answer to the finished file: the program had changed 36 cells, and **all 36 were worse than before**. What was
found, in the order in which it was repaired:

| What went wrong | Whose mistake | Repair |
|---|---|---|
| Where AI and PDF text disagreed, the PDF's text won without a word | program | neither wins in silence: it is a fault, and is named |
| A heading over the whole table lost its width in the file | program | such tables are written as HTML |
| Right answers about unknown symbols were refused, because the AI had copied a sliver of the next line too | program | the sliver is cut away |
| The new test script said 23.5% | script | it loaded the tests before it switched to "content" |

On the 280 table tests of the held-out half, content rose from 94.3% to 97.1%. These pages had been looked at by then, so this
shows that repairs worked, not how good the program is on new pages.

**Why there were two scores.** 88.6% and 94.3% came from the same files. The first is the benchmark's own rule, which also fails a cell for a
space or a dash written differently. The second ignores such things. Neither looks at the page.

Every run now keeps a detailed log (`--log`), so each failure can be followed from the page to the file.

## 23 Dec 2026: a review of the code finds wrong values that passed as verified

Another AI read the new code and proved 12 faults by running small made-up examples. The worst: "12 12" read as "12 13" passed, because "12" does stand
in the cell; a grade "+++" that was lost passed as a drawn line; "≠0.05" passed for "=0.05"; and a table with more than 12 disputed values
named only 12 of them. All are repaired, each with a test ([tests/test_check_disputes.py](../tests/test_check_disputes.py)). None of the tests, the
benchmark or the planted errors had shown them. The planted errors now find fewer gaps as well: 85 of 606 merged rows are missed (90 before the repairs), 62 of 630 merged columns (64), and the one changed digit that had slipped through is caught. Four more misses move a lone ":" or "-" into an empty cell, which changes no value. On the 240 known pages no score and no "verified" mark changed.

## 23 Dec 2026: are the repairs general, or made for one paper?

The demand: no repair may fit only one paper or situation. So each is tried on documents it was not made from.

| Repair | Seen to act in | Verdict |
|---|---|---|
| Legend beside a figure joins it | 1 of about 530 documents | made for one paper: taken out |
| A heading over the whole table keeps its width | tables of 10 different documents, three AIs | general: kept |
| Slivers of neighbouring lines that the AI copied are cut away | the paper it was made from, and 3 of 42 unused documents with such symbols; right in all 4 | general: kept |
| Whole known set after the review's repairs | 240 pages, 0 tests lost, 0 verified tables lost | kept |
| All repairs together, on 40 table pages first met after them | 97.2%, against 97.1% on the studied half | no sign of a fit to the studied pages |

One later repair (a heading over the whole table) came from those 40 pages. Before it, content on the first 20 of them was 95.4%, after
it 96.2%. The final run therefore uses 118 other pages.

## 23 Dec 2026: can an AI answer questions from the file?

One AI wrote 48 questions about four papers while looking at the pages only (20 about tables, 20 about figures, 4 about formulas
or notation, 4 about sentences that run over a page), with answers and tolerances. Two others answered them, each seeing one
kind of file and not knowing how it was made: ours, or the plain text of the PDF (`pdftotext -layout`). Answers were judged by
meaning.

| Right answers | Our files | Plain text |
|---|---|---|
| Tables, 20 | 20 | 17 |
| Figures, 20 | 20 | 5 |
| Formulas and running text, 8 | 8 | 8 |
| All 48 | **48** | **30** |

These are papers the program was built and repaired on, an AI wrote and graded the questions, and the files were made before the
last repairs (every passage the answers quoted is unchanged in the final files). This compares with plain text, not with a chatbot that also looks at the pages of an uploaded PDF. One run, one kind of AI.
The answerers' remarks led to three repairs: page marks that named the wrong page, half a caption that was lost, and "σ" copied
as "r", because the PDF says so.

## 23 Dec 2026: letters that are not what the PDF says

17 PDFs of the benchmark sample and the test papers use a font that holds only symbols, yet stores them as ordinary letters or
digits. Compared with the page by eye, the stored letter was wrong in 16: "Twenty lg of protein" for μg, "c² = 15.17" for χ², "20.04"
for −0.04. The exception is ITC Symbol, an ordinary typeface. No benchmark test notices this. Five kinds of font are now
translated by a fixed table: one is the font's own alphabet (52 of 52 letters agree with PDFium's copy of it), the others hold only
pairs that were compared with a printed page. Everything else is read by the AI.

## 23 Dec 2026: does it help to tell the AI what the paper is about?

52 figures from the test papers, read once with and once without the title, the abstract and the sentences about the figure. Two AIs
judged the pairs without knowing which was which.

| | Without | With |
|---|---|---|
| Wrong statements | 14 | 8 |
| Statements about things not to be seen | 17 | 11 |
| Important things missing | 19 | 20 |
| Preferred (36 ties) | 7 | 9 |

A small gain, so it is kept. No printed value was wrong in either. As a trap, 27 charts were read with a false claim as
background: it was never repeated.

## 23 Dec 2026: graphics chip or processor

Layout model, 12 pages on an Apple laptop: processor 0.166 s a page; graphics chip 0.203 s, same regions; neural chip 0.173 s,
but other regions on all 12 pages. It stays on the processor.

## 23 Dec 2026: a small model on the same computer

`--server` with llama-server and Qwen3-VL-4B, one paper of 30 pages: about 19 s a page, 2 tables verified, 3 doubtful, 5 failed.
The run was cut short, so this is no score for the model. It showed that twelve requests at once made most of them time out; now
there are two. The repaired version has not been run with a real local model.

## 23 Dec 2026: olmOCR-bench sample, held-out half (the deciding run)

120 pages that were not looked at while building, 511 tests written by Ai2. Figures switched off, because no test asks about
them. The code was frozen first; one later change to the checker altered no line of this output.

| Share of tests passed | Old | New |
|---|---|---|
| Tables, 280 tests | 65.4% | **88.6%** |
| Reading order in several columns, 152 tests | 63.2% | **78.9%** |
| Page headers and footers left out, 79 tests | 41.8% | **91.1%** |

By the rule written before the run, the new pipeline replaces the old one. 142 tests fail only in the old one, 14 only in the
new one. One run each, so differences of a point or two mean nothing.

| | Old | New |
|---|---|---|
| Tables: PDFs with text / scans | 64.2% of 243 / 73.0% of 37 | 88.9% / 86.5% |
| Columns: PDFs with text / scans | 64.0% of 136 / 56.2% of 16 | 80.9% / 62.5% |
| Headers: PDFs with text / scans | 42.5% of 73 / 33.3% of 6 | 93.2% / 66.7% |

The old pipeline never tried to remove headers, so that row says little about its quality. Its table failures were looked at:
tables run together into lines of text, or several columns in one cell, not a notation the test cannot read.

For orientation only, numbers published with [the benchmark](https://github.com/allenai/olmocr) for the whole set and for
versions from 2025; we did not run these tools:

| | Tables | Columns | Headers |
|---|---|---|---|
| Marker 1.6.2 | 69.8 | 71.0 | 87.1 |
| MinerU 1.3.10 | 60.9 | 59.0 | 96.6 |
| Mistral OCR API | 60.6 | 71.3 | 93.6 |
| olmOCR | 70.2 | 79.4 | 93.4 |

Ours is a sample of 120 pages, theirs is everything, and all of them have moved on since.

**Is the benchmark strict about the wrong things?** Its tests compare spelling. `--content` compares only letters, digits, signs and
decimal marks, for both pipelines alike:

| Held-out half, content only | Old | New, final code |
|---|---|---|
| Tables, 280 tests | 72.5% | 94.3% |
| Reading order, 152 tests | 73.0% | 88.8% |

The gap between old and new stays, so it does not come from notation. Several of the remaining misses are errors in the expected
text.

**After the deciding run** its failures were looked at and letters without a name were repaired, so this half is no longer
unseen. The final code gives 88.6%, 80.3% and 91.1%.

## 23 Dec 2026: olmOCR-bench sample, dev half

120 pages, figures switched off (no test asks about them). This half was looked at while building, so it flatters the new
pipeline.

The run of the old pipeline was stopped after 116 of the 120 pages; both are scored on those.

| | Old | New | Old, content only | New, content only |
|---|---|---|---|---|
| Tables, 245 tests | 65.7% | 91.0% | 69.8% | 92.7% |
| Reading order, 155 tests | 66.5% | 81.9% | 82.6% | 92.3% |
| Headers and footers, 83 tests | 48.2% | 89.2% | | |

Where the new pipeline still fails, most cases are the benchmark expecting another spelling or a different order of
unrelated blocks; the rest are real misses. They were not re-labelled: every miss counts as a miss.

## 23 Dec 2026: errors planted in verified tables

`attack_checker.py` over 111 tables from 57 documents, 5,376 planted errors, final code.

| Planted error | Got through |
|---|---|
| Two cells of a row or a column swapped; labels moved down a row; a value lost; the last digit raised; a minus added or lost; stars lost; the dash between two numbers lost; two numbers written as one | 0 of 3,444 |
| A digit changed | 0 of 600 (10 are counted as misses: the digit was put right, only a hyphen or space in the cell differs) |
| A lone colon moved into the empty cell beside it | 1 of 60; it carries no value |
| Two rows written as one | 111 of 624; every value is still there, but in one row |
| Two columns written as one | 66 of 648; the same |

Not planted, and known to pass: a value printed once and shown as belonging to several rows.

Three earlier versions of this test were wrong and are worth remembering. The latest did not plant lost dashes inside a cell;
a reviewer showed that 10⁻⁵ written as 10⁵ was called verified. The first of all used the checker's own comparison and so
could not see that lost minus signs passed. The second was too small to include a table whose "±" has no name in the PDF;
beside such a symbol, a changed digit passed.

## 23 Dec 2026: two generated papers with known answers

80 pages, never used while building. Scored with the old project's scorer after translating the notation.

| | Paper A (39 pages) | Paper B (41 pages) |
|---|---|---|
| Table cells right | 260 / 260 | 295 / 295 |
| Values printed in charts, screens and forms, with the right label | 53 / 53 | 53 / 53 |
| Heat-map values present | 16 / 16 | 24 / 24 |
| Values estimated from axes, within the tolerance | 40 / 40 | 38 / 38 |
| Arrows of diagrams, right way round | 30 / 30 | 30 / 30 |
| Significance brackets | in the description only | in the description only |
| Words lost from the text | 0 | 1 |
| Time | 33 s | 36 s |

Three medians per paper were compared by hand, because the scorer does not read box-plot tables. Generated pages are clean;
this says little about messy real ones.

## 23 Dec 2026: real papers

Reader: Gemini, through Antigravity.

| Paper | Pages | Time | Tables verified | Checked against |
|---|---|---|---|---|
| HCI article | 27 | 31 s | 5 of 5 with printed text; 3 are pictures and stay unchecked | hand-made reference: 83 of 84 rows right (old: 76) |
| Food-label study | 12 | 22 s | 4 of 4 | value-to-label pairs: 108 of 126 found (old: 38) |
| Retail review | 34 | 25 s | 17 of 17 | pairs: 18 of 18 (old: 18) |
| Navigation review, not used while building | 30 | 22 s | 10 of 10 | two pages read by eye: one caption in the wrong order, fixed |
| OCR report, not used while building | 14 | 17 s | 4 of 4, and 9 of 9 formulas | eight formulas read by eye: right; numbers were repeated, fixed |

Old pipeline on the first three with its own fastest setting (Codex and a local model, so another AI): 144 s, 56 s and 40 s.
On an older 16-item list written for the first paper, the old pipeline scored 13 and the new one 12. Some items ask for the
old file's notation; that this explains the whole difference was not proven.

The Claude reader was tried once, on the OCR report: 4 of 4 tables, 9 of 9 formulas, 20 s. The Codex reader has not been run
in its final form: its usage limit was reached, probably by a benchmark run of the old pipeline on the same day.

## 23 Dec 2026: old pipeline with Codex, discarded

A first baseline with Codex stopped when the usage limit was reached half-way. Its scores mix read and unread pages and are not used.

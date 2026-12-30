# The benchmark of 27 December 2026: results and appendix

What does somebody with a folder of papers and an AI gain with paper2ai, against the plain PDFs and against other converters? The plan, with the expectation written before the run: [BENCHMARK.md](BENCHMARK.md).
60 arXiv papers from 15 fields that nobody had used before; files made with the published version (commit `9491e72`). "With search" is a first version of the search, since rebuilt (newer numbers: [RESULTS.md](RESULTS.md), 29 December); it uses the same files.

**Three measures, never to be mixed:** (1) *Converting*: what it takes to make the file from the PDF, in price, tokens and time, once for each paper. (2) *Correctness of the file*: whether its text, tables and figures are the same as on the printed page; no question is asked. (3) *Asking*: what a question to an AI about the finished file takes, in tokens, price and time, and whether the answer is right. A right answer does not prove a right file, because an AI may open pictures or see through a mistake. In all tests below Claude Sonnet converted; Haiku, Sonnet and Opus in the tables are the AIs that asked.

## The result

Main number of each need, fixed before the run. "Better" is said only where the interval of the difference (99.3%, because there are seven needs) leaves out 0.

| | What a researcher needs | **paper2ai** | MinerU 4.5.5 | The plain PDFs | Verdict |
|---|---|---|---|---|---|
| 1 | **Correctness of the file.** Numbers to trust: tables right in the file, of 174 | **99.4%** | 82.8% | not a converter | **better than MinerU** |
| 2 | **Asking.** The right page to cite, 116 questions (Haiku) | **91%** | 40%; agent mode 78% | 76% | **better than both**, with the small AI |
| 3 | **Asking.** Compare: 59 tables with groups copied right (Haiku) | 58 | 56; agent mode 56 | 55 | no difference shown |
| 4 | **Asking.** Check a draft: right verdicts on 134 claims (Haiku) | **134** | 126; agent mode 128 | 131 | **better than MinerU**, level with the PDFs |
| | the same with the stronger Sonnet | 133 | 134; agent mode 134 | 134 | level |
| 5 | **Asking.** Find all studies that fit, 31 papers, F1 (Haiku) | 94% | 91%; agent mode 91% | 93% | level |
| 6 | **Asking.** One file and nothing else, 116 questions (Haiku) | **115** | 86 | 111 | **better than MinerU**, level with the PDFs |
| 7 | **Asking.** Tokens for checking a draft (Haiku) | 365,000 | 595,000; agent mode 640,000 | 461,000 | **fewer than MinerU**; with search fewer than all |

**All seven ways side by side** (Haiku unless stated)

| | paper2ai | with search | MinerU, files | MinerU, agent mode | Marker | MarkItDown | The PDFs |
|---|---|---|---|---|---|---|---|
| Tables and figures, one file, 75 | 75 | same files | 45 | | 48 | 49 | 70 |
| Tables and figures, claims in a draft, 95 | 95 | 93 | 89 | 89 | 70 | 71 | 92 |
| Tables right in the file, 174 | 173 | same files | 144 | | 99 | 42 | |
| Right page to cite, 116 | 106 | 105 | 46 | 91 | 20 | 43 | 88 |
| Tables with groups copied, 59 | 58 | 57 | 56 | 56 | 41 | 49 | 55 |
| A draft, 134 claims | 134 | 131 | 126 | 128 | 109 | 110 | 131 |
| A draft with Sonnet, 134 claims | 133 | 134 | 134 | 134 | | | 134 |
| Long conversation, 116 questions | 116 | 113 | 111 | 114 | 86 | 87 | 113 |
| All studies that fit, F1 | 94.3% | 92.5% | 91.1% | 90.5% | 92.7% | 90.7% | 93.0% |
| Tokens for a draft, thousands | 365 | 198 | 595 | 640 | 594 | 486 | 461 |
| Seconds for a draft | 41 | 31 | 61 | 67 | 68 | 71 | 60 |

"With search" is the first version of the search, frozen before the run; it uses the same converted papers with an index and the commands `survey`, `find` and `read`. "Same files": not asked again. Empty: not run.

**The same by part of the paper** (Haiku; split afterwards, so a description and not one of the seven planned comparisons)

| | paper2ai | MinerU, files | MinerU, agent mode | Marker | MarkItDown | The PDFs |
|---|---|---|---|---|---|---|
| Figures, one file, 35 | **35** | 5 | | 9 | 11 | 30 |
| Figures, claims in a draft, 35 | **35** | 29 | 30 | 11 | 13 | 33 |
| Figures, long conversation, 35 | 35 | 32 | 33 | 9 | 9 | 34 |
| Text, one file, 41 | 40 | 41 | | 41 | 41 | 41 |
| Text, claims in a draft, 39 | 39 | 37 | 39 | 39 | 39 | 39 |
| Text, long conversation, 41 | 41 | 39 | 41 | 39 | 39 | 41 |
| Tables, one file, 40 | 40 | 40 | | 39 | 38 | 40 |
| Tables, claims in a draft, 60 | 60 | 60 | 59 | 59 | 58 | 59 |
| Tables, long conversation, 40 | 40 | 40 | 40 | 38 | 39 | 38 |
| **Tables and figures together,** one file, 75 | **75** | 45 | | 48 | 49 | 70 |
| **Tables and figures together,** claims in a draft, 95 | **95** | 89 | 89 | 70 | 71 | 92 |

**Everybody gets the text; the programs differ in everything else.** Tables and figures together, lead of paper2ai (99.3%): over MinerU's files 40.0 points with one file (27.2 to 52.9) and 6.3 in a draft (1.0 to 13.5; its agent mode the same, 1.0 to 13.8), over the PDFs 6.7 (0.0 to 15.3) and 3.2 (0.0 to 9.1), which may be chance. To this come the page to cite and the tables in the file itself.
Taken apart, these leads in answers come from the figures; questions about a table were answered about equally well from every file, because the AI often sees through a badly converted table. Whoever takes the numbers from the file itself does not have that help.
Not compared here: formulas. An older test on known pages found all signs of displayed formulas in 98.1% with ours and 97.3% with MinerU ([RESULTS.md](RESULTS.md)).

- **Against the plain PDFs:** as right, not more right; better pages to cite with the small AI (one run; with Sonnet level, 97% and 97%); 0.6 to 0.7 times the time for drafts and tables. Fewer tokens for tables (0.83 times); for drafts no sure difference (0.79; 0.64 to 1.03), and none for finding all studies (1.38; 0.93 to 2.06). With search: 0.43 times the tokens for a draft, 0.57 for a table.
- **Better than MinerU at:** everything around the text: tables in the file, figures without a picture at hand, the page to cite, work with one file alone, checking a draft with a small AI, tokens and time for drafts and tables.
- **MinerU is as good, or nearly, at:** single facts in long conversations (111 to 114 against 116 of 116), copying a table, finding all studies; and with the stronger Sonnet in both tasks we gave it, drafts and long conversations, apart from tokens and time. **And better at:** price (free; ours about $0.49 a paper), no account, nothing leaves the computer, more file types and languages.
- **Take the PDF itself** for a quick question on one paper.

## Appendix A: every number

**A1. Tables in the files**, judged by meaning by Claude Opus 5.6 without names, then by blind readers against the page

| | right, of 174 | wrong without a warning | right with a warning | no AI: tables exact | no AI: rows exact |
|---|---|---|---|---|---|
| paper2ai (reader Sonnet 5.6 low) | 173 (99.4%) | 1 | 5 | 69.0% | 84.8% |
| MinerU 4.5.5 `standard` | 144 (82.8%) | 30 | 0 | 68.4% | 84.2% |
| Marker 2.2.1 `fast` | 99 (56.9%) | 75 | 0 | 62.1% | 83.1% |
| MarkItDown 0.1.10 | 42 (24.1%) | 132 | 0 | 35.1% | 64.3% |

Lead over MinerU 16.7 points (99.3%: 9.4 to 25.1), 29 tables right only in ours, none only in MinerU's. **Counted without an AI there is no difference** (0.6 points, −3.5 to 4.8): that count asks for the exact numbers of a row and does not see a heading over the wrong column. The judge saw 15 of 15 planted digits.

**A2. Check a draft**, 27 drafts, 134 claims, 66 false (32 on tables, 16 on figures, 18 on text)

| Haiku 5.5 low | right | false found: tables, figures, text | true accused | not found | right page | tokens a draft | seconds |
|---|---|---|---|---|---|---|---|
| paper2ai | 134 | 32, 16, 18 | 0 | 0 | 120 | 365,495 | 41.0 |
| paper2ai with search | 131 | 32, 16, 18 | 0 | 3 | 120 | 198,257 | 31.4 |
| The PDFs | 131 | 31, 15, 18 | 1 | 1 | 116 | 460,628 | 60.1 |
| MinerU, agent mode | 128 | 32, 15, 18 | 1 | 5 | 112 | 640,429 | 67.3 |
| MinerU, files | 126 | 32, 14, 18 | 4 | 4 | 110 | 595,024 | 60.9 |
| MarkItDown | 110 | 30, 6, 18 | 0 | 22 | 86 | 486,135 | 70.9 |
| Marker | 109 | 32, 5, 18 | 1 | 24 | 98 | 593,981 | 68.2 |

Lead of paper2ai in points (99.3%): MinerU's files 6.0 (1.5 to 12.1), its agent mode 4.5 (0.7 to 9.6), the PDFs 2.2 (0.0 to 6.2), Marker 18.7 (10.8 to 27.6), MarkItDown 17.9 (10.2 to 26.8). Most of the wrong verdicts are about figures: 6 of 8 with MinerU's files (4 not found, 2 true claims accused; the other 2 are true sentences of the text accused), 4 of 6 in its agent mode, 2 of 3 with the PDFs, 24 of 25 with Marker, 22 of 24 with MarkItDown. MinerU's files missed no false claim on a table.

| Sonnet 5.6 low | right | right page | tokens a draft | seconds | dollars |
|---|---|---|---|---|---|
| paper2ai | 133 | 121 | 203,390 | 24.3 | 0.235 |
| paper2ai with search | 134 | 123 | 135,425 | 19.0 | 0.192 |
| The PDFs | 134 | 123 | 223,140 | 39.7 | 0.209 |
| MinerU, files | 134 | 121 | 290,248 | 33.2 | 0.266 |
| MinerU, agent mode | 134 | 122 | 323,804 | 43.4 | 0.284 |

**A3. Copy a table**, 59 tables with headings over several columns or groups of rows, Haiku

| | right | wrong | not found | tokens | seconds |
|---|---|---|---|---|---|
| paper2ai | 58 | 0 | 1 | 82,487 | 14.1 |
| paper2ai with search | 57 | 0 | 2 | 57,316 | 14.8 |
| MinerU, files | 56 | 2 | 1 | 159,329 | 24.2 |
| MinerU, agent mode | 56 | 2 | 1 | 138,093 | 21.4 |
| The PDFs | 55 | 3 | 1 | 99,706 | 23.7 |
| MarkItDown | 49 | 9 | 1 | 90,002 | 25.4 |
| Marker | 41 | 17 | 1 | 133,924 | 25.2 |

Lead over MinerU 3.4 points (0.0 to 12.0), over the PDFs 5.1 (0.0 to 15.2): no difference shown; over MarkItDown 15.3 (4.5 to 29.8), Marker 28.8 (15.4 to 45.5). The AI repaired 14 of the 16 tables that MinerU's files have wrong. Four of the wrong copies are mild (MarkItDown 2, Marker 1, PDFs 1).

**A4. One file and nothing else**, Haiku; the AI app opens the file, chat windows were not tested. MinerU's pictures lie beside its file and were not given

| | figures, 35 | tables, 40 | text, 41 | all, 116 | lead of paper2ai (99.3%) |
|---|---|---|---|---|---|
| paper2ai | 35 | 40 | 40 | 115 | |
| The PDFs | 30 | 40 | 41 | 111 | 3.4 (−1.7 to 9.6) |
| MarkItDown | 11 | 38 | 41 | 90 | 21.6 (13.0 to 29.9) |
| Marker | 9 | 39 | 41 | 89 | 22.4 (13.2 to 31.9) |
| MinerU | 5 | 40 | 41 | 86 | 25.0 (16.2 to 33.9) |

Mostly the AI says "not in the file" (MinerU 28 times, 2 wrong answers).

**A5. Find all studies that fit**, three questions, 7, 20 and 4 papers to find, three runs, Haiku. A small test

| | F1 | with people, of 7 | with code or data, of 20 | with language models, of 4 | wrongly named, all runs | tokens | seconds |
|---|---|---|---|---|---|---|---|
| paper2ai | 94.3% | 7, 7, 6 | 14, 16, 17 | 4, 4, 4 | 3 | 386,190 | 51 |
| The PDFs | 93.0% | 6, 6, 7 | 15, 15, 15 | 4, 4, 4 | 2 | 279,840 | 61 |
| Marker | 92.7% | 6, 6, 6 | 14, 15, 16 | 4, 4, 4 | 0 | 437,694 | 66 |
| paper2ai with search | 92.5% | 6, 5, 6 | 16, 16, 16 | 4, 4, 4 | 1 | 353,152 | 66 |
| MinerU, files | 91.1% | 6, 6, 6 | 15, 15, 15 | 4, 4, 4 | 6 | 362,000 | 61 |
| MarkItDown | 90.7% | 6, 6, 5 | 16, 16, 16 | 4, 4, 4 | 4 | 279,055 | 60 |
| MinerU, agent mode | 90.5% | 6, 6, 6 | 15, 15, 16 | 4, 4, 4 | 6 | 536,453 | 95 |

**A6. 40 questions in one conversation**, 116 questions, Haiku, all seven at the same time (run 4)

| | right | figures | right page | right in the summary at the end | tokens a question | seconds |
|---|---|---|---|---|---|---|
| paper2ai | 116 | 100% | 91.4% | 97.4% | 382,926 | 8.0 |
| MinerU, agent mode | 114 | 94.3% | 78.4% | 92.2% | 709,952 | 10.8 |
| paper2ai with search | 113 | 97.1% | 90.5% | 94.0% | 342,385 | 6.3 |
| The PDFs | 113 | 97.1% | 75.9% | 96.6% | 477,837 | 8.8 |
| MinerU, files | 111 | 91.4% | 39.7% | 94.8% | 525,560 | 6.8 |
| MarkItDown | 87 | 25.7% | 37.1% | 72.4% | 363,395 | 9.3 |
| Marker | 86 | 25.7% | 17.2% | 70.7% | 406,456 | 8.4 |

Right page, lead of paper2ai (99.3%): MinerU 51.7 points (37.7 to 66.7), its agent mode 12.9 (1.8 to 24.4), the PDFs 15.5 (4.4 to 27.4). Three earlier runs with Sonnet: paper2ai, MinerU and the PDFs 116 of 116 each time, Marker 78%, MarkItDown 80%; pages 97, 95 and 97%; there the PDFs took fewer tokens than ours (ours 1.16 times, 98.75%: 1.07 to 1.27). We saw no clear loss towards the end of a conversation.

**A7. Tokens and seconds, times those of the other** (99.3% interval)

| | against the PDFs | against MinerU's files | against its agent mode |
|---|---|---|---|
| Draft, Haiku, paper2ai | 0.79 (0.64 to 1.03); time 0.68 | 0.61 (0.49 to 0.79); 0.67 | 0.57 (0.45 to 0.73); 0.61 |
| Draft, Haiku, with search | 0.43 (0.29 to 0.60); 0.52 | 0.33 (0.23 to 0.45); 0.52 | 0.31 (0.21 to 0.43); 0.47 |
| Draft, Sonnet, paper2ai | 0.91 (0.79 to 1.04); 0.61 | 0.70 (0.59 to 0.86); 0.73 | 0.63 (0.54 to 0.76); 0.56 |
| Draft, Sonnet, with search | 0.61 (0.48 to 0.76); 0.48 | 0.47 (0.36 to 0.60); 0.57 | 0.42 (0.33 to 0.52); 0.44 |
| Table, Haiku, paper2ai | 0.83 (0.73 to 0.93); 0.60 | 0.52 (0.45 to 0.60); 0.59 | 0.60 (0.52 to 0.69); 0.66 |
| Table, Haiku, with search | 0.57 (0.49 to 0.67); 0.62 | 0.36 (0.31 to 0.42); 0.61 | 0.42 (0.36 to 0.49); 0.69 |
| Find all, Haiku, paper2ai | 1.38 (0.93 to 2.06); 0.85 | 1.07 (0.73 to 1.63); 0.84 | 0.72 (0.41 to 1.14); 0.54 |

**A8. Converting the 60 papers, once:** paper2ai 1,783 s one after the other, $29.57 at list prices; MinerU 1,776 s, its agent library 2,081 s; Marker 239 s; MarkItDown 148 s; the last three tools are free. In money the conversion hardly pays itself back.

## Appendix B: what was asked, and how it was judged

The examples are made up, because the papers are not ours to quote; they have the form of the real ones.

| Task | Example | Right means |
|---|---|---|
| Table in the file (A1) | the table as each program wrote it, beside the printed page | nobody who has only this version would be misled about a value |
| Draft (A2) | "Lee and Roth (2026) report an accuracy of 81.2 for the small model." The table gives 81.2 to the large one | verdict "contradicted"; for true claims "supported" |
| Copy a table (A3) | "Copy Table 2 with all its headings" | every value under its column and group, in its row |
| One file, long conversation (A4, A6) | "In the study of bus delays in two cities, which line of Figure 3 is highest in May?" | the value or name printed there |
| Find all (A5) | "Which of these papers studied people, and how many took part?" | every paper that fits, and no other |

False claims held the value of another row or of the neighbouring column, the wrong curve or direction in a figure, or another condition.


- **The page decides, not the answer key.** Before the run three readers compared all 135 claims with the printed page: 134 keys right, one unclear and thrown out. Four of 120 questions had been thrown out before for the same reason.
- **Every answer called wrong was looked at again** by a fresh reader who saw the page and the answer, but no program's name: 10 in the drafts of Haiku, 33 tables, 24 in A4 and A6. All were wrong. So is the one false claim that Sonnet missed with our files: the page prints −0.117*, the draft gave the neighbour's −0.096**. Our file had the row right, with its column names, and the AI had read it. Asked again ten times each, with ours, with search, with MinerU's files and with the PDFs, this draft was judged without a mistake all 40 times. So it was a slip of the AI. The score stays 133, because only this draft was repeated. 70 answers called right, ten of each way, were looked at too: all right. For the drafts and tables called right there was no such second look, though the plan had promised one.
- **Close calls:** 7 of the 24 wrong answers in A4 and A6 are near misses, such as a value read slightly off an axis, or the right value with a wrong remark; none of the 7 is ours. Counted as right they would change no verdict above. Four copied tables are mild cases, see A3.
- "Find all": two AIs of different companies read every paper and agreed on 177 of 180 decisions; the others were settled on the page.
- All ways had the same words, tools and minutes. In drafts, tables and "find all" the AI with the PDFs met 13 refused files in 1,228 steps and went on another way each time; in the 428 steps of the long conversations with Haiku (A6) none was refused. The steps of the single files (A4) were not recorded, so we cannot say it for the PDFs there. In the three runs with Sonnet 5 of 765 steps were refused.

## Appendix C: what this does not show

- All papers come from arXiv: digital text, English. No scans, other languages, Word files or publishers' PDFs here.
- Claude answered, judged and is our reader. Our descriptions of figures and the questions on figures both come from Claude looking at pictures; Gemini confirmed the answers to the questions.
- One run for drafts, tables and single files. No person took part.
- MinerU `advanced`, Marker `balanced` and `vllm` were not run; they need other hardware.
- Planned and dropped: finding a changed number in an abstract (every file holds the true one), and filling one row (too easy, 14 of 14 with the worst files).
- We build paper2ai. The plan was written first to keep us honest; do it again and tell us.

## Appendix D: do it again

```bash
python evaluation/new_papers.py PAPERS
python evaluation/score_new_papers.py cut PAPERS
python evaluation/score_new_papers.py judge PAPERS
python evaluation/score_new_papers.py report PAPERS
python evaluation/long_use_questions.py PAPERS
python evaluation/check_draft.py make PAPERS
python evaluation/check_draft.py ask PAPERS OUT --arm pdf ours-claude-sonnet-5-6-low mineru marker markitdown --model claude-haiku-5-5:low
python evaluation/check_draft.py report PAPERS OUT
```

Between the first and the second line each program converts the papers of `PAPERS/pdf` into `PAPERS/out/NAME`. `ask_rows.py`, `find_all.py`, `ask_long.py` and `ask_papers.py` (one file) are run like `check_draft.py`; the first lines of each say how.
Questions and papers are under the rights of others and are not published here.

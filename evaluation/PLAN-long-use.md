# Plan: a working day with 60 new papers

> **Stopped on 27 December 2026, 00:46.** Parts A and B are done but for the PDFs with Haiku. The repeats, part C, the agent mode of MinerU and the search command did not run. What goes on, and what does not count, stands in [BENCHMARK.md](BENCHMARK.md).

Written on 26 December 2026, before the first paper was downloaded. Changes after that are listed at the end, with their reason. Results go to [RESULTS.md](RESULTS.md).

## Why a new test

The tests so far asked "is this table right?" and "does a new chat find this one fact?". Nobody works like that. People put a folder of papers before an AI and
keep asking, for an hour, in one conversation. A strong AI reads one table from one PDF as well as our program does (measured twice, [RESULTS](RESULTS.md)). So the questions are now:

1. **What reaches the AI?** How many tables does each converter hand over right, in meaning?
2. **What does the AI answer?** The same AI, the same questions, only the files differ.
3. **What happens over a long conversation?** Does it stay right, does it remember, and how do time and tokens grow?
4. **When has a conversion paid for itself,** its own time and price counted?

## Papers

60 arXiv papers, 4 from each of the 15 fields of [PLAN-new-papers.md](PLAN-new-papers.md), by the same rule and script, handed in up to 20 November 2026 (the newest first), without the
papers of the two earlier tests. Up to 4 tables a paper, drawn with the same seed. If a field does not have 4 such papers among its 100 newest, it gives fewer; that is reported.
Nobody opens a paper before all programs have run.

## Programs

| Name | What | Setting |
|---|---|---|
| paper2ai | the published version (commit `9491e72`), a frozen copy | its recommended reader, Claude Sonnet 5.6 (low) |
| MinerU | 4.5.5, newest | `standard`, as a zip, so that its pictures lie beside the text as files. Its plain Markdown holds them as long strings of letters, which would only hinder an AI |
| Marker | 2.2.1, newest | its default on a Mac (`fast`) |
| MarkItDown | 0.1.10, newest | default |
| The PDFs | no conversion | the AI may open pages as pictures or take their text out, as it likes |

Nothing in our program is repaired between freeze and score.

## Part A: tables, by meaning first

As in PLAN-new-papers.md, same scripts: judged by Claude Opus 5.6 without names against the printed page and the authors' LaTeX, "right" means nothing in it would mislead a reader. Then every table called
wrong, and 10 called right of each program, is looked at by a fresh agent without names; its verdict counts. 20 planted and 20 clean controls. **Second number:** the strict count without any AI (all numbers of a LaTeX row in one row, in order, nothing else).
The PDF given to an AI is not a converter; it takes part in B, where the question is what the AI answers. That it reads single tables as well as ours is known and stays in the text.

## Part B: long conversations

**Questions.** 120: 40 about a value in a table, 40 about a figure, 40 about running text; two for each paper, of two kinds, by a fixed rotation. The paper gives what is drawn by hash, nobody picks:

- *Table:* a script draws a number cell from the authors' LaTeX. Opus 5.6 sees the page and words a question with only that answer. The key is the LaTeX.
- *Figure:* a page with a figure is drawn. Opus 5.6 sees the page and asks for something only the figure shows. Gemini reads the answer from the same page without the key. Only if both agree does the question stay; else the next page is drawn.
- *Text:* a page is drawn. Opus 5.6 asks for one finding and quotes its sentence; a script must find the quote in the PDF.

A question describes the study, never the file, the page or the number of the table. The writers see no converted file. If a paper cannot give a kind, it gives a text question; reported.

**Conversations.** 3 of 40 questions each, in an order drawn by hash. One Claude Code conversation for each, never cleared, in the folder of 60 papers; one question after the other. The 41st request: *"Make a table of everything I asked you today: my question in short, the value, the paper, the page."*
It shows what the AI still knows at the end.

**Models and runs.** Claude Haiku 5.5 (low) and Claude Sonnet 5.6 (low). Up to three full runs of each, in this order: Haiku 1, Sonnet 1, Haiku 2, Haiku 3, Sonnet 2, Sonnet 3. The weekly allowance must not pass 90%; a run that cannot be finished in all arms
is left out in all arms. How many runs there are is never decided after a look at right and wrong. The arms take turns, five conversations at once, one of each arm.

**Scores**

| | What | How |
|---|---|---|
| 1 | Right answers of 120 (main) | Opus 5.6 by meaning, without knowing the arm; every "wrong" is looked at |
| 2 | Wrong answers that sound sure | wrong, not "not found" |
| 3 | Right by the letter | the key's value stands in the answer, by script |
| 4 | Right at the end | the values in the last table |
| 5 | First and last 10 questions of a conversation | the same score, to see whether it gets worse |
| 6 | Right page | printed or counted |
| 7 | Seconds, tokens, price: for each question and added up | as the app reports them |
| 8 | Break-even | seconds and dollars of the conversion added; after how many questions are we ahead of the PDFs? |

**Comparisons named beforehand:** paper2ai against MinerU, Marker, MarkItDown and the PDFs, on right answers, for each model. A question counts with its share of right runs. Interval: drawing papers again 10,000 times. "Better" is said only if the 95% interval, widened for four comparisons (98.75%), leaves out 0.

**What would count against us**

- The PDFs give as many right answers. Expected for Sonnet; then the only gain is time and tokens, and we say so.
- MinerU gives as many right answers: then for questions its free files do as well.
- The conversion is not paid back within 120 questions.
- Our files lead to more wrong answers that sound sure than any other arm.

All arms, kinds, models and runs are reported, whatever they show.

## Known limits, before the start

One publisher (arXiv), so every paper is good digital text; Claude answers, judges and is our reader (Gemini only checks figure keys); the questions ask for single facts, which is easier than a review; one computer; MinerU and Marker have larger modes that need other hardware.
Five conversations at once make every arm slower than one alone, all alike.

## Order of work

Rehearsal of every step on the 8 older papers of the earlier rehearsal, repairs there, freeze of program, scripts and questions, then the runs.

## Changes after the rehearsal, 26 December 2026, before any new paper was opened

Rehearsal: 8 older papers, 16 questions, one conversation for each arm, Haiku. Right: paper2ai 16, MinerU 16, the PDFs 13, Marker 13, MarkItDown 12.

1. **3 conversations of 40 questions instead of 6 of 20.** After 16 questions a conversation held about 80,000 of the 1,000,000 tokens the AI can hold, too few to show whether long use does harm.
2. All five arms of a conversation run at the same time, so that each meets the same speed of the service.
3. MinerU's zip also holds a JSON file with the same text; it is taken out, so that a search does not find everything twice.
4. "usable" is asked for as yes or no, because the reader takes no other kind of answer. No question changed.

## Drawn and frozen, 26 December 2026, 21:35

60 papers, 175 tables, 51 papers left out by the rule (listed, not published); none was in an earlier test. The first draw broke off at a damaged download after 16 papers and was started again with the same rule; such a file now counts as "cannot be opened".
Program (commit `9491e72`), scripts and list of tables are in a frozen copy, fingerprint of the fingerprints `2011e8cd43f57532…`. Until then no program had run on these papers and nobody had opened one.

## Changes during the runs, 26 December 2026, 23:00 to 23:20

1. **Two faults of the measuring script that touched the PDFs only.** An AI with the PDFs turns pages into pictures or text in a temporary folder. It was not allowed to open pictures there, so it copied them and tried again (22 times in run 1). And all
   conversations shared that folder, so a later one could find text that an earlier one had taken out. Now each conversation has a temporary folder of its own and may read it. The PDF answers of run 1 were thrown away and asked again. No other arm had opened a file there, so their answers stay.
   This was found and repaired when the scores of run 1 were known; the first answers had 117 (Haiku) and 119 (Sonnet) right.
2. From run 2 on, the conversations of both models run at the same time, ten at once instead of five.
3. **Three tables were cut out wrongly by the script** (reported by the blind reviewers before any total was known): for one MinerU table the script took another table of its file, for one it joined two of MinerU's tables, and in one it lost a printed line that ours, MinerU's and Marker's files have.
   Corrected for all and looked at again by a fresh reviewer: ours 173 instead of 172, MinerU 144 instead of 142, Marker 99 instead of 98 of 174.
4. **A sixth arm, added after run 1:** `mineru-agent`, the PDFs with the library and the instructions that MinerU offers to AI agents (its `SKILL.md` of 26 December, word for word, plus one line saying that the papers are already loaded). Run once with each model, after the others, and so without the same moment of the service.
5. **Disputed keys.** Every question that any arm got wrong goes to a reviewer who sees the page, the question, the key and the answers without names. What is found wrong or readable in two ways is corrected or dropped for all arms.
6. **The repair under 1 did not work** (found on 27 December, just after midnight, because the PDFs with Haiku fell from 117 right in runs 1 and 2 to 102 in run 3). The shell of the AI app always uses one shared temporary folder, and the app never lets the AI open a file there. Most conversations found a way round after one failed try;
   the three of run 3 stopped looking at pictures and answered "not found". That says something about our script and nothing about PDFs. Now every arm is told: "If you need temporary files, put them into the folder ./.work", which it may read. All nine Haiku conversations with the PDFs are asked again (alone, so not at the same moment as the other arms).
   Sonnet always found the way round (at most one failed try in a conversation of some 80 steps) and keeps its answers.
7. **The same fault was in the older tests** (`ask_library.py`, `ask_paragraphs.py`): with the PDFs, 40 of 338 questions of the library test and 9 to 12 of 16 paragraphs with Sonnet met the locked folder, nearly all of them questions about pictures. Those questions are asked again with both arms at the same time.
8. **Disputed keys settled:** of 20 questions with an answer called wrong, a reviewer without names confirmed 16 keys, found one wrong (2611.28333v2 figure) and two readable in two ways (2611.28357v1 text, 2611.33200v1 text). One more (2611.27973v2 figure) it called right but close; ours was nearly the only arm that had it right, so it goes too. All four are out for every arm: 116 questions remain.

## Two additions, 27 December 2026, 00:40, before any of their results existed

**Why.** Can MinerU's files hold 82.8% right tables and still lead to 100% right answers? They can: the table questions ask for one number. 7 of 37 concerned a table that MinerU got wrong, and in all 7 the asked number itself was in the file; what was broken was a heading, a power of ten or a merged row. So part B says little about tables.

**Part C: a whole row.** For every table of part A that has one, a script draws a row (a label of its own, no merged cell, at least 3 numbers): 106 rows of 50 papers, whatever any program made of them. One new chat for each: "give every value of this row with the full name of its column". Haiku; the PDFs, ours, MinerU, Marker. Opus judges by the authors' LaTeX, without names:
right only if every value is there and under a column name that cannot be mistaken. Added after part A was known, so it is no blind test of the programs, but no row was chosen by result. Rows with merged cells are left out, which favours the programs that write those wrongly.

**A search command of our own (`ours-find`).** 98 to 99% of the tokens of a long conversation are the conversation itself, sent again at each step. So fewer steps and smaller finds are what saves tokens, not a shorter file. A trial command, `paper2ai find "words"`, prints the best passages of all papers with paper, page, section, and for table rows their group and column names (BM25, no AI).
It comes with an instruction of 1,100 letters for the AI, as MinerU's agent mode comes with one of 11,700. It was built after looking at the commands of part B, and tried without AI on these 120 questions and 85 of the library test, then in two rehearsals on the 8 older papers. So its result here is a promise and not a clean score; that needs questions nobody has used. Three runs with Haiku, one with Sonnet, not at the same moment as the other arms.
Against us: no fewer tokens than the PDFs with Sonnet, or fewer right answers than our files without the command.

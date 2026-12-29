# The benchmark: one plan, its result page first

> **Done on 27 December 2026, 03:45.** All results, filled in: [BENCHMARK-RESULTS.md](BENCHMARK-RESULTS.md). Below stands the plan as it was before the run.

Written on 27 December 2026. It replaces the later parts of [PLAN-long-use.md](PLAN-long-use.md), which stays as the record of what was done before. The pilot is described in section 3a.

**Question of the benchmark:** somebody has a folder of papers and an AI. What do they gain with paper2ai, against the plain PDFs and against other converters, and what does it cost?

## 1. What a researcher needs, and how each need is tested

Chosen by what people do with papers, before any result, also where another tool should win.

| | The need | The test | Size | Truth |
|---|---|---|---|---|
| 1 | **Numbers I can trust.** A wrong value that looks right ends in my thesis | Tables of the files against the page; how many are wrong without a warning | 174 tables | LaTeX and page. **Done** |
| 2 | **Find a fact and cite its page** | 40 questions in one conversation, on tables, figures and text | 116 questions, 3 runs | settled keys. **Done**, but for the PDFs with Haiku |
| 3 | **Compare studies**: a table of theirs goes into mine | Copy a table with grouped headings or rows, every value in its place | 59 tables | LaTeX |
| 4 | **Check a draft**, mine or one I review | Find the false claims among true ones, correct them, give the page | about 30 drafts, 150 claims, half of them on tables | settled keys, LaTeX |
| 5 | **Find all studies that …** without missing one | Three questions over all 60 papers, each with a value for every hit | 3 questions, 7, 20 and 4 papers to find, 3 runs | two readers of every PDF, disagreements settled on the page |
| 6 | **Only one file at hand**, no folder, no search | The AI opens one file and nothing else; questions on its tables, figures and text | 116 questions | settled keys |
| 7 | **Cheap, fast, easy, private** | Seconds and tokens of every task above; time, price and steps to convert and set up; what leaves the computer | all | measured, or read in their documents with a link |

**Not tested, and said so:** scans (ours only, earlier), other languages, Word and PowerPoint files, formulas, real people. MinerU claims all but the last of these.

**The main number of each need, fixed before the run.** Only it may carry the word "better"; everything else is told beside it. 1: tables right by meaning. 2: right page (right answers are level, known already). 3: tables copied right. 4: right verdicts on all claims. 5: studies found, minus those wrongly named. 6: right answers. 7: tokens of tasks 3 to 5.
"Better" needs an interval that leaves out 0 at 99.3% (95% shared among seven needs), from drawing whole papers again.

**Dropped after a review of this plan:** "find the changed number in an abstract". All files hold the true abstract as text, so comparing two texts solves it, and no tool could differ.

## 2. The result page

Four small tables, one chart, and the sentences below. This is all that goes on the front page; everything else goes to RESULTS.md. `…` is to be measured; a number that stands here is measured and clean.

**Table 1. Are the files right?** 174 tables of 60 new papers

| | Tables right, by meaning | wrong without a warning | strict count, no AI |
|---|---|---|---|
| **paper2ai** | 99.4% | 1 | 69.0% |
| MinerU 4.5.5 | 82.8% | 30 | 68.4% |
| Marker 2.2.1 | 56.9% | 75 | 62.1% |
| MarkItDown 0.1.10 | 24.1% | 132 | 35.1% |

**Table 2. Does the work come out right?** Claude Haiku 5.5, a new chat for each task

| The AI works with | Compare: table copied right, 59 | Check a draft: right verdicts; false claims found / true ones accused | Find all: studies found / wrongly named | Page to cite right |
|---|---|---|---|---|
| The PDFs | … | … | … | … |
| **paper2ai** | … | … | … | … |
| **paper2ai with search** (a version in development) | … | … | … | … |
| MinerU, its files | … | … | … | … |
| MinerU, its agent mode | … | … | … | … |
| Marker | … | … | … | … |
| MarkItDown | … | … | … | … |

Sonnet 5.6 does "check a draft" too, for the PDFs, both of ours and both of MinerU's: does the picture hold with a stronger AI?

**Table 3. One file and nothing else** (MinerU's pictures taken out of its file, see below; the AI app opens the file, chat windows themselves are not tested): right answers on figures (35), tables (40), text (41)

| The PDFs | **paper2ai** | MinerU | Marker | MarkItDown |
|---|---|---|---|---|
| … | … | … | … | … |

MinerU's plain Markdown holds its pictures as long strings of letters (2 MB for a paper), which no chat takes. They are taken out, as somebody would have to do.

**Table 4. What does it take?**

| | Tokens and seconds, mean of tasks 3 to 5 | a question in one long conversation | Converting 60 papers, once | To set up | Leaves your computer |
|---|---|---|---|---|---|
| The PDFs | … | … | nothing | nothing | what you ask |
| **paper2ai** | … | … | 30 min, $29.57 | 0.3 GB, one command, an AI account | pictures of tables and figures |
| **paper2ai with search** | … | … | the same, and 1 s for the index | the same | the same |
| MinerU, its files | … | … | 30 min, free | 3.8 GB, no account | nothing |
| MinerU, its agent mode | … | … | 35 min, free | 3.8 GB, a server, two settings, a skill | nothing |
| Marker | … | … | 4 min, free | 0.9 GB, no account | nothing |
| MarkItDown | … | … | 2.5 min, free | 0.2 GB, no account | nothing |

**Chart:** right work against tokens, one dot for each way.

**The sentences**, whatever comes out:
1. Against the PDFs: "… as right / more right / less right, with … of the tokens and … of the time."
2. **Better than MinerU at:** every row of section 1 where the interval of the difference leaves out 0, with both numbers.
3. **MinerU as good or better at:** all others, with both numbers, and what it does that we do not.
4. Take something else if: "…".

### The tasks in detail

No new paper is converted: the 60 papers of PLAN-long-use.md with the files of every program are there, made with the published version.

- **Copy a table** (`ask_rows.py`): all 59 of the 174 tables that have headings over several columns or groups of rows, as the authors' source says.
- **Check a draft** (`check_draft.py`): some 30 paragraphs of 5 sentences, each about another paper, about half of them false in the ways that matter: the value of the neighbouring column or row, a lost minus sign, the wrong curve or direction in a figure, another condition. Half rest on a table, so that some 40 false table claims can show a difference of about 20 points; the rest on figures and text. A fresh reader checks every claim and its key on the page before any AI is asked. A table value that stands elsewhere in the paper is not used (this rule comes from an earlier plan for the search).
- **Find all** (`find_all.py`): (a) studies with human participants, and how many took part; (b) papers that say where their code or data can be had, and the address; (c) papers that test a language model, and the names of the models. Every PDF is read for these three by Opus and by Gemini; where they differ, the page decides. The three questions are fixed here, before anybody looked how many papers they fit.
- **One file and nothing else:** the settled questions of need 2, all of one paper together. The AI may open that one file, as `ask_papers.py` does it, and has no shell.

## 3. Before anything counts

1. **Hard enough?** A pilot on the 8 older papers, Haiku, best and worst way. If they are less than 10 points apart, the task is made harder. If the PDFs stand above 95%, the page says that this task cannot show a gain in rightness.
2. **The script is fair?** MinerU's agent mode and Marker are piloted too, before they count. Every way may read its files, write temporary files and open its pictures. Ten records of each way are read step by step for refused commands. (This is where the last benchmark failed, for the PDFs.)
3. **Frozen:** tasks, scripts, judge and this page. After that only a fault of a script changes anything, for every way alike, and all of its answers are asked again. New ideas go to a list for later.
4. The PDFs and paper2ai always run at the same time, with the same words.

### 3a. The pilot, 27 December, 01:00, 8 older papers, Haiku

| | Right verdicts on 15 sentences | One row of a table, 14 | A table with groups, 5 |
|---|---|---|---|
| paper2ai | 15 | 14 | 5 |
| The PDFs | 14 | 13 | 5 |
| MinerU, its files | 13 | 13 | 5 |
| MarkItDown | 11 | 14 | 2 |

- "Fill one row", planned at first, was **too easy** (14 of 14 with the worst files) and is replaced by the whole table, for tables with groups only.
- Every way opened its files and pictures; one refused command in 34 records with the PDFs, for a text file, which the AI then read in the shell.
- Expect the PDFs, MinerU and paper2ai to stand close together on "copy a table". Then the page says that this task shows no difference between them.

**What we expect**, written before the run: with search or without, ours beats MinerU's files on false table claims, on the page to cite and on figures in a chat; MinerU is level on finding single facts; its agent mode is level on pages; the PDFs are as right as ours and take more tokens. MinerU wins on price, privacy, file types and languages.

### 3b. Before the start, 27 December, 02:24

- 27 drafts, 135 claims on 5 papers each: 60 on tables (32 false), 35 on figures (16), 40 on text (19). False table claims hold the value of another row (18) or of the neighbouring column (14); no lost minus was drawn.
- Three fresh readers compared all 135 claims with the printed page: 134 keys right, one unclear, which is out for every way.
- Pilot of the ways that were missing, same 15 claims: paper2ai with search 15 right (129,000 tokens a draft), MinerU's agent mode 14 (778,000), Marker 11 (522,000). MinerU's agent mode had met one refused picture; it now gets one line more than its own instruction: write pictures into the working folder.

- "Find all": Opus 5.6 and Gemini Helium read all 60 papers; they agreed on 177 of 180 decisions. Settled on the page before any way was asked: 2611.28219v1 counts (its references name the archive), 2611.25860v1 and 2611.28397v1 can be seen both ways and count for nobody. With 31 papers to find this is a small test, and it is called so.

## 4. Scoring

Opus 5.6 judges by meaning, without names. Every answer called wrong and ten called right of each way are looked at again by a fresh reader, without names, on the printed page. Intervals from drawing papers again. Haiku for all ways, Sonnet in "check a draft" for five of them. One run, "find all" three; the long conversations showed at most two answers of difference between runs. The long conversation is asked once more with Haiku in all seven ways at the same time (run 4), with today's words; runs 1 to 3 stay beside it.

**Against us, and said on the front page if it happens:** the PDFs are as right and take no more tokens; MinerU finds as many false claims; true sentences are accused more often with our files.

**The appendix** (`BENCHMARK-RESULTS.md`, linked from the README; added on 27 December): for each task what was asked, with examples from papers under a free licence only; how many of what kind; every way's full numbers with intervals; every kind of mistake with its count; what was thrown out and why; commands to do it again. The questions themselves name papers of others and stay unpublished; they are given on request.

## 5. What we have, and what does not count

| | State |
|---|---|
| Table 1 | clean |
| Long conversation: paper2ai, MinerU, Marker, MarkItDown, three runs with each model | clean |
| Long conversation: PDFs with Sonnet, three runs | usable: one refused command in some conversations, noted |
| Long conversation: PDFs with Haiku | **void**, locked folder |
| Library test of 24 December and writing test of 26 December: times, tokens and figure questions with the PDFs | **void** for the same reason; the README on GitHub still shows them |
| Rehearsals with 8 papers, among them 105,000 tokens with a search command | not a result |

## 6. Split with the benchmark of the search

**One link, added on 27 December, 02:00, before anything was asked:** the search, then in development, takes part here as a seventh way, from a frozen copy. It gets the same converted files as paper2ai, its own first file and index, and an instruction for the AI, as MinerU's agent mode has one. Nobody tuned it on these papers.

That one asks whether search and memory help: PDFs, our files, our files with memory, on the 107 papers of the library, with open questions. This one asks how we stand against the PDFs and other tools, on 60 papers nobody had used. No task is run twice.

## 7. Cost

At list prices, from what the same steps cost before.

| Step | Dollars |
|---|---|
| Write and check the drafts, pilot | 13 |
| Copy a table, six ways, Haiku, with judge | 11 |
| Check a draft, six ways with Haiku and three with Sonnet | 20 |
| Long conversation again with Haiku, seven ways, one run | 19 |
| Second look at the wrong ones | 10 |
| paper2ai with search, all tasks | 8 |
| Find all: two readers of 60 papers, seven ways, three times, judge | 28 |
| One file and nothing else, five ways | 5 |
| **Together** | **about 115, or 5% of a week.** Order: 4, 3, the long conversation, 6, 5. If the week reaches 95%, what is left is not started, and the page says so |

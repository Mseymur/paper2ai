# Plan: does the program help a researcher with a whole library?

Written on 23 Dec 2026, before any question was asked. It replaces question 5 of [PLAN.md](PLAN.md) for one use we had in mind: a thesis
with a folder of papers, an AI that starts from nothing in each chat, claims to verify, studies to compare. Results go to [RESULTS.md](RESULTS.md).

## Why the earlier numbers were small

They came from one to four papers. An AI can read four papers whole. What was read about others points the same way:

| Source (who read how much: [reading log](../docs/RESEARCH.md#reading-log)) | Papers for the AI | Converted files against PDFs |
|---|---|---|
| CLEAR ([2611.38876](https://arxiv.org/abs/2611.38876)) | the paper of the question | better in 4 of 6 pairs, 1.6 to 18.1 times cheaper; 19 questions, written from the converted files |
| OfficeQA Pro ([2603.08655](https://arxiv.org/abs/2603.08655)) | an archive of 89,000 pages | right answers 48 to 54%, 36 to 56%, 18 to 29%; 4 to 9 times faster. Its PDFs had their text removed, which favours the converted files. With one of the three models the converted files cost more ($5.93 against $4.55 a question) |
| Long-document QA ([2609.29933](https://arxiv.org/abs/2609.29933)) | one long document | an agent that searches read about 20,000 tokens a question instead of 80,000 to 154,000 for the whole PDF, with better answers (62.5 against 53.8%; 63.4 against 57.0%). **Against us:** converted text *without* its pictures was worse than the PDF on one of the two sets (48.0 against 53.8%), mostly on charts and figures, and equal on tables |

**Expectation, open to being wrong:** the more papers, the larger the saving of tokens and time. For right answers a gain on tables and figures, and none on
plain sentences, which any extracted text holds.

## The library

A research library of 107 published papers and theses from one field (human-computer interaction), 2,683 pages. Copied, the originals are never touched. Left out by rule: the same file
or DOI twice, over 400 pages, one page, and whatever is not literature. Five of them were used while building the program; no question is about those.
The program was frozen before the conversion (its fingerprint is kept with the run, which is not published) and runs with its recommended model, as a new user would have it.

## Arms

Same AI app (Claude Code), same tools (read files, search in files, shell commands to read), same words, a new chat for each question. Only the folder differs:

| Arm | Folder | Why |
|---|---|---|
| **PDF** | the PDFs | What people have. The AI may also run `pdftotext`, so this is the strongest normal use, not a weak one |
| **Free converter** | each PDF converted by MarkItDown (Microsoft) | If any text did the job, our program would not be needed |
| **Marker** 2.2.1, `fast` | each PDF converted by Marker, the default on a Mac | Added on 24 Dec 2026, while the other arms were running and before any answer had been graded: MarkItDown alone is a weak rival |
| **paper2ai** (folder `lines`, called `ours` in the results) | our files and the list `papers.md`, in the shape decided after the trial, see below | |

Answering models: Haiku 5.5 and Sonnet 5.6, low effort. The pilot may drop one arm of one model for cost, never after seeing right or wrong.

## Tasks

| | Task | Questions | Where the right answers come from |
|---|---|---|---|
| **Find** | One value or finding somewhere in the library. Half of the questions name authors and year, half only describe the study; none gives the file | 45 on sentences, 40 on tables and figures | Sentences: an evidence ledger of 809 facts with quotes and pages, compiled earlier for another project. Tables, figures: written by Opus 5.6 from pictures of the pages, which sees neither text nor converted files |
| **Verify** | "Smith et al. found X. Does the paper say so?" with the page | 80 claims, half made wrong by changing one value, direction or name | the ledger; facts not used for Find |
| **Compare** | Fill one table for four user studies at a time: design, participants, device, conditions, measures | 4 tables, 80 cells | the ledger's study tables |

- Questions are drawn by a hash of the fact's name, not picked, at most 3 for each paper and task.
- An answer key that is itself wrong is worse than none: the ledger's quotes are looked up in the PDF's text by script, and every question that all arms fail or on which arms
  differ is checked against the page before the score is final. A key found wrong is corrected for all arms and listed.
- The pilot uses 12 questions that do not count. It may change the tools and the wording, not the arms or the scoring.

- No arm's instructions name a tool or a way to work: what the AI does with a folder of PDFs by itself is what people get. Every command is kept,
  so that the PDF arm can be split by how it read (as pages or with `pdftotext`).
- The arms take turns in random order, at most four chats at a time for Haiku and three for Sonnet. Other light work may run on the computer; it meets all arms alike. A chat that ends without an answer is tried again, three times in all; then the
  question counts as not answered, and the number of these is reported for each arm. Only a usage limit stops the run, which says nothing about the arm.

## Scores

1. **Right answers** (main), judged by Opus 5.6 from meaning, without knowing the arm, in random order. "Not found" and wrong are counted apart, because a wrong
   value that sounds sure does the harm.
2. **Tokens, price, seconds, steps** per question, as the app reports them.
3. **Right page** named, printed or counted, in Verify.
4. **What the conversion costs** (tokens from the reports, dollars from the kept replies), and after how many questions it is paid back.
5. **Cells right** in Compare, described without a test, because 80 cells come from only 4 chats for each arm.

**Decision rule.** Main comparisons: paper2ai against PDF and against the free converter, for each model, on right answers of Find and Verify together. Exact two-sided McNemar
test, corrected for the four (Holm). Tokens: the ratio with a 95% interval from resampling papers. "Better" is said only when the test holds, otherwise "no difference shown".
Every arm, model and task is reported, whatever it shows.

## Limits known before

The answer keys for tables and figures and the readings in our files both come from Claude models looking at pictures, so the same misreading could be scored as right. Disputed
keys of tables are therefore settled with the PDF's own text, not with another look by the same kind of model.

One field (HCI), one library, one company's AI app, English. The ledger was itself made with an AI's help and holds more sentences than table values. The answering models may know some
papers from training; this helps all arms alike. The chat windows of claude.ai, ChatGPT and Gemini are not tested. The PDFs stay on one computer, apart from what the
Claude account of the test reads; nothing of them goes into git.

## What the trial changed (24 Dec 2026, before the first counted question)

Eleven trial questions, none of them counted, Haiku 5.5, three rounds. Read by hand, step by step:

- On sentences and ordinary tables all arms were equally right. Ours was better on figures only.
- Ours needed **more** steps than the others. Two causes, both ours: a folder for each paper with the long name twice, so that the first list of files was cut
  off; and one line for each paragraph, so that every search hit returned a whole paragraph.
- So the shape of our files was changed, not a word of their content: all papers side by side, pictures apart in `files/`, one sentence on each line.
  Steps per question went from 7.0 to 6.5 and time from 11.2 to 9.4 s (PDFs: 7.6 and 17.2 s; free converter: 6.8 and 14.8 s). Tokens stayed about equal in all arms
  (98,000 to 111,000).
- MarkItDown refuses one PDF of 172 MB by default. Its limit was raised, so that no arm lacks a paper.
- **Expectation changed:** with a small model no saving of tokens is expected any more. Every step resends the instructions of the AI app, and that weighs more than the
  text found.
- The program's text, tables and figures stay as frozen; repairs made since (joined letters, watermarks, merged rows) are not in this test.

# Evaluation: how paper2ai is measured

| Script | What it answers |
|---|---|
| `olmocr_bench.py` | How do we do on tables, columns and headers of papers chosen and marked by others? |
| `attack_checker.py` | Does the table checker notice errors planted on purpose? |
| `ablate_check.py` | What does each part of the table check find? The same errors, with one part switched off at a time; asks no AI |
| `completeness.py` | Is every line that a person sees on the page in our file? No AI |
| `poppler_lines.py` | The same, asked of another program (Poppler), so that a fault of our own PDF reading shows |
| `compare_tools.py` | How do several programs do on the same benchmark pages, and how sure is the difference? |
| `new_papers.py`, `new_papers_convert.py`, `score_new_papers.py`, `new_papers_by_eye.py`, `new_papers_report.py` | Are tables of papers nobody has seen right, against the authors' own LaTeX? In this order (`new_papers_by_eye.py again` puts items that must be looked at anew on one more sheet); plan: [PLAN-new-papers.md](PLAN-new-papers.md) |
| `library_questions.py`, `ask_library.py` | Does an AI find the right answers in a folder of many papers, with our files, the PDFs or other programs' files? Plan: [PLAN-library.md](PLAN-library.md) |
| `make_scans.py`, `scan_errors.py`, `score_scans.py` | How many words of a scanned page are wrong, and does the AI mark them? Pretend scans with known text, in this order; plan: [PLAN-scans.md](PLAN-scans.md) |
| `ask_paragraphs.py` | Does an AI check a written paragraph against its sources better, or with less effort, from our files? Plan: [PLAN-writing.md](PLAN-writing.md) |
| `long_use_questions.py`, `ask_long.py`, `ask_rows.py`, `check_draft.py`, `find_all.py`, `long_use_report.py` | The benchmark of 27 December: long conversations, tables to copy, drafts to check, all studies on a topic. `other_apps.py` lets Codex and Gemini answer. Plan: [BENCHMARK.md](BENCHMARK.md) |
| `ask_doubts.py` | Does an AI pass on that a value is marked as uncertain? Plan: [PLAN-doubts.md](PLAN-doubts.md) |
| `ask_papers.py` | The same with a few papers |
| `judge_tables.py` | Is a table that fails the benchmark really wrong? Two AIs compare it with the page |
| `trace_errors.py` | At which step does a right answer turn wrong: the AI's, or one of ours? |
| `compare_models.py` | Which model at which effort reads tables best for its price? |
| `score_tables.py` | Which rows of a hand-checked transcription are right in a converted file? |

The plan of the first study is [PLAN.md](PLAN.md). Each script says how to run it in its first lines. Scores are in [RESULTS.md](RESULTS.md).
`olmocr_bench.py score ... --content` compares what is said, not how it is written.

## Rules

Written 23 Dec 2026, before the new pipeline had produced any score. Changes are dated here, before the run they affect.
The benchmark itself is not in this repository: get `allenai/olmOCR-bench` from Hugging Face.

## What counts as worse, in this order

1. A wrong value, label or link that looks right.
2. A check that says "fine" about broken output.
3. Broken structure: split rows, a caption on the wrong figure.
4. Something missing, and said to be missing.
5. Looks.

A gain in 4 never pays for a loss in 1.

## The sets

| Set | Who wrote the answers | Use |
|---|---|---|
| `olmOCR-bench`: tables, multi-column, headers/footers | Ai2 (outside) | The main gate. Split by hash of the file name: **dev** half for tuning, **held-out** half scored only at the end. PDFs without a text layer are reported separately |
| Three papers (not in git) | checked against the page image | Regression only; five months of tuning went into them |
| Two generated papers | the generator | Charts, diagrams, tables and scans with known answers. Generated, not evidence about real papers |
| Unseen real papers | read by eye against the page | Final check. Not opened while building |

## How runs are done

1. Old and new pipelines are scored by the same script on the same files.
2. The rebuild is kept only if, on the held-out half, it beats the old pipeline on tables **and** multi-column and is not worse
   on headers/footers. Otherwise the old pipeline is pruned instead.
3. Every number goes to `RESULTS.md` with date, setting and number of runs.
4. No rule in the code may name a paper, caption, page number or author.
5. If a test answer is wrong, it is listed as wrong, never quietly dropped.

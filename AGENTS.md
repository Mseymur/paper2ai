# paper2ai: where things are

Turns academic PDFs into Markdown files that an AI can analyse, review and write with, instead of the PDFs. What helps with these three jobs comes first; checking tables is a means.

| You want to | Go to |
|---|---|
| Use it | [README.md](README.md), then [docs/USAGE.md](docs/USAGE.md) |
| Change the converter | [src/paper2ai/](src/paper2ai/), starting with `convert.py`; each file says its job in its first line. Letters come from `pdf.py`, `objects.py` and `fonts.py` (letters that are not what the PDF says), web addresses from `addresses.py`, running heads and page numbers from `furniture.py`, lines drawn on the page from `drawn.py`, printed page numbers from `numbering.py`, the first file of a folder, `00-START-HERE.md`, from `overview.py`, what the AI is told from `prompts.py` and `context.py`, the AIs themselves from `reader.py`, `apps.py` and `servers.py` |
| Change the search or the guide an AI gets | `index.py` keeps the index, `passages.py` picks what is shown, `commands.py` holds `find`, `read` and `survey`; the guide's words stand in `prompts.py`, its files are written by `overview.py` |
| Change how a table is checked | `check.py` compares the AI's table with the printed words, `merged.py` looks for two rows or columns in one, `continued.py` joins a table that goes on over the page, `visuals.py` asks the AI and writes the notes |
| Find out why a paper came out wrong | convert it again with `--log` and read `log.md`: every question, answer, check and change. The kept answers make it the same run |
| Know why it is built this way | [docs/DECISIONS.md](docs/DECISIONS.md) |
| Read how it works and what was measured, as a paper | [docs/paper/paper.pdf](docs/paper/paper.pdf), built from `paper.typ` with `typst compile --root . docs/paper/paper.typ`; its numbers come from `evaluation/RESULTS.md` |
| Change a picture of the README or the paper | [docs/images/draw.py](docs/images/draw.py), the opening film [draw_film.py](docs/images/draw_film.py), and [draw_hero.py](docs/images/draw_hero.py) for readers who want no motion and for the paper; the icon of the app and its browser tab, and the picture for GitHub [draw_icon.py](docs/images/draw_icon.py); their letters are outlines, made by [take_letters.py](docs/images/take_letters.py) |
| Use it as an AI agent | [docs/FOR-AI-AGENTS.md](docs/FOR-AI-AGENTS.md) |
| Change the page of `paper2ai app` | [src/paper2ai/web/](src/paper2ai/web/): `page.js` what is shared, `steps.js` the three boxes, `papers.js` the papers, `below.js` the rest. Served by `app.py`; the list of papers is `library.py`, folder windows `desktop.py`, the icon and the second double-click `launcher.py` (the easy install is [install.sh](install.sh)), API keys `keys.py` and `companies.py` |
| See what was read and measured before building | [docs/RESEARCH.md](docs/RESEARCH.md) |
| Measure a change, or see current scores | [evaluation/README.md](evaluation/README.md), [evaluation/RESULTS.md](evaluation/RESULTS.md) |
| Know how it compares with MinerU, Marker and others | [docs/COMPARISON.md](docs/COMPARISON.md) |
| Find test papers | they are copyrighted and not in this repository; [evaluation/README.md](evaluation/README.md) says how to get your own |

## Rules

1. **Words are copied from the PDF, never retyped by an AI.** An AI only says how a table is arranged, what a figure shows, how
   a formula is written, and what a scan or an unnamed symbol says. Whatever it says is checked, or marked as unchecked.
   Where the AI and the PDF's text disagree, neither wins in silence: ask again, then show both. The PDF can be wrong too.
2. **Wrong data that looks right is the worst fault**, then a check that passes broken output, then broken structure, then
   missing data, then looks. If something cannot be read, say so in the file; never ship a guess as fact.
3. **No rule for one paper or situation.** Rules use geometry, fonts and positions, never a caption, name, page number or author. A rule must
   help or leave alone at least three different documents.
   No rule goes in or out without a run over all test papers that counts what it repairs and what it breaks. At the third
   repair in one place, look for the cause underneath. Deleting text needs near certainty: clutter is harmless, a lost sign is not.
4. **Never loosen a check or silence a warning to get a better number.** Prove a checker with `evaluation/attack_checker.py`.
5. Changing a prompt in `prompts.py` means every paper is read again: kept replies belong to the exact prompt.
6. **Every number says what it measures**, in every text, table, picture and on the page of the app: **converting** (making the file: price, tokens, time, once), **correctness of the file** (the same as on the printed page, no question asked) or **asking** (a question about the finished file: tokens, price, time, right answers). They stand in tables of their own; an overview may show them together only in groups with these three names. Beside it stand the AI that did it, how many papers, and "compared with what". "Saves 40% tokens" alone is not a statement.
7. Nothing copyrighted goes into git: no papers, no converted text of papers, no answers taken from them.

## Before you say it works

```bash
pytest && ruff check src tests evaluation
```

Then convert at least three different papers, compare the new files with the old ones (`diff`), run the dev half of the
benchmark, and write the numbers into `evaluation/RESULTS.md`. Report what you did not check.

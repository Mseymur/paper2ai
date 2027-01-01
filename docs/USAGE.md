# Using paper2ai

How to install it stands in the [README](../README.md#quick-start).

## Without a terminal

`paper2ai icon`, or "Put an icon on this computer" at the bottom of the page, makes an icon that opens the page with a double-click: in the folder `Documents/paper2ai`, beside your papers, and among your programs (Applications on a Mac, the start menu on Windows); on Linux only the latter. `paper2ai icon desktop` and the button put one on the desktop too. The easy install of the README makes them by itself. Windows was not tried by a person yet. The icon is made on your computer, so no system warns about it.

- Double-click it again to get back to the page. The program goes on in the background until you press "Quit" at the top, also when you close the tab.
- The easy install keeps everything in `~/.paper2ai/program` (about 220 MB, with a Python of its own). To remove paper2ai, quit it, then delete that folder and the icons. Your papers are not in there, but in `Documents/paper2ai/My papers` or the folder you chose.
- An icon does not see API keys that you set in a terminal; add them on the page.
- If nothing opens, look into `~/.paper2ai/app.log`.

## Which AI reads the pictures

To read tables, figures, formulas and scans, paper2ai uses an AI you already have. Any one of these will do:

| AI | What you need | Where parts of the paper go |
|---|---|---|
| [Antigravity](https://antigravity.google) (Gemini), [Claude Code](https://claude.com/claude-code) or [Codex](https://github.com/openai/codex) | the command-line app, installed and signed in. Claude Code needs a paid Claude plan (Pro, Max or higher), Codex a paid ChatGPT plan such as Plus; Antigravity also works with a free Google account | that company, under your own account |
| Claude, Gemini or an OpenAI model with an API key | a key; you pay the company for each paper. Add it on the page of `paper2ai app`, or set `ANTHROPIC_API_KEY`, `GEMINI_API_KEY` or `OPENAI_API_KEY` | that company |
| Ollama, LM Studio or llama.cpp on your computer, or any server with an OpenAI-style API | a model that can see pictures; those on your computer are found by the page and by `paper2ai models` | that server; with a local one, nothing leaves your computer |
| none | nothing | nowhere |

Claude Sonnet and Gemini were measured on 72 papers and gave about equally good files; those of ChatGPT (`gpt-6.1-terra`, through Codex) and of Claude Haiku alone were weaker in figures: a small AI answered 78 to 79% of our questions from them instead of 87 to 88%. The three ways with an API key have not been tried with real papers in this version. Models on
your own computer were tried on 48 pages with tables: Qwen 3.5 with 9 or 4 billion parameters passed 88% and 87% of the tests (Claude Sonnet 5.6: 92%), with 2 billion only 66%. We had studied these pages before, so expect less on others.
They needed close to a minute a page on a Mac with 24 GB of memory. How well they describe figures was not measured.

What is sent: pictures of tables, figures, formulas, scanned pages and paragraphs with symbols the PDF cannot name, each with
its text and caption. With a figure go the title, the abstract (or the first long paragraph) and the sentences that mention
the figure. Other paragraphs stay on your computer. Think of this before converting an unpublished paper.

What it costs: with Claude Sonnet 5.6 $0.57 a paper in one test and $0.80 for papers with many figures, at list prices; in save mode (`--first`, below) $0.28 and $0.51. With a subscription you pay nothing extra, but it
uses up part of your allowance. Up to 12 requests run at once.

## Use

In your browser: this opens a page on your own computer with three steps.

1. **Which AI converts.** An AI app you have, an API key, a model on your own computer, or no AI. The page helps you sign in, lets you pick the model, and tries it on a small test table. A key is kept in the key store of your computer (Keychain, Credential Manager or Secret Service), not in a file.
2. **Which papers.** Drop PDFs or whole folders, or choose them.
3. **Where they go.** Into `Documents/paper2ai/My papers`, unless you press "Change" and choose another folder. Each paper is saved there by itself as soon as it is converted.

Below, all papers stay listed by folder, also the next time, with those you or an AI agent converted in the terminal. The × takes a paper off the page only; its files stay in your folder. Only where that folder could not be made are you asked for one; until then a paper waits in `~/.paper2ai/unsaved`, also when you close the program; if you take such a one off the page, it is deleted at the next start.
When a folder was moved or renamed, the page asks where it is.

```bash
paper2ai app
```

Or on the command line:

```bash
paper2ai paper.pdf
```

The result is `converted/paper.md`: give it to the AI. Its pictures and `report.json` go to `converted/files/paper/`.
Converting the same paper again replaces these files; another paper with the same name gets `paper (2)`.

| Option | What it does |
|---|---|
| `paper2ai folder/ another.pdf` | converts several papers, also those in folders inside the folder, as Zotero keeps them |
| `-o results` | writes to another folder |
| `--reader claude` | picks the AI: `agy` (Antigravity), `claude`, `codex`, `none`, or with your API key `anthropic-key`, `google-key`, `openai-key`; without it, the first app installed, in this order, never one that is paid with a key |
| `--server http://localhost:11434/v1 --model NAME` | uses your own server; a key, if it needs one, goes in `PAPER2AI_API_KEY` |
| `paper2ai papers` | lists the papers converted so far, with their folders |
| `--unlisted` | does not add the results to that list and to the page |
| `paper2ai models` | lists the AIs and models you can use, whether you are signed in, and what to do if not |
| `--model NAME` | picks the model; `paper2ai models` lists the names. For Claude we recommend `claude-sonnet-5-6:low` |
| `--log` | also writes `log.md` beside the pictures: every step from question to finished table, to find out why something came out wrong |
| `--first claude-haiku-5-5:low` | the save mode: a cheaper model of the same AI reads tables and formulas, and the one of `--model` is asked only where the check finds a problem. Figures go to the model of `--model` at once, because no check would find a small model's faults there. On the page: "Save mode". On ten papers all 125 facts of nine tables were right, as with Sonnet alone, and Sonnet read 112,000 tokens a paper instead of 276,000 |
| `--search` | normally not needed: in a folder with 20 or more converted papers your AI gets a search of its own by itself. It finds the paper and shows whole passages, tables and figure descriptions in one step. With this option it is made in a smaller folder too. It needs an AI that can run commands on this computer, such as Claude Code. Checking drafts against 72 papers, Haiku read 157,000 tokens a draft instead of 408,000 (1.2 cents instead of 1.8) and Sonnet 211,000 instead of 276,000 (27 cents instead of 31), both as right as without. `paper2ai index FOLDER --off` turns it off for good in a folder, `paper2ai index FOLDER` on again; the papers stay the same. On the page: the switch "Search in large folders" |
| `--together N` | how many papers of a folder are converted at the same time: up to 3 by default, 1 with an API key or a server of your own. More is faster, uses about 3 GB of memory each, and reaches the limit of a subscription sooner; `--together 1` keeps the computer quieter. The files are the same |
| `--no-figures` | keeps figures as pictures only, for about half the price. Good when your AI can open the pictures in `files/`; not when you upload the one Markdown file to a chat |
| `paper2ai app --port 8800` | opens the page on another port |

Converting a paper a second time is free: replies are kept in `~/.cache/paper2ai/replies`. Delete that folder to forget them.

The list of your papers is `~/.paper2ai/library.json`; it holds the folders, not the papers. To keep these two folders elsewhere, set `PAPER2AI_CACHE` and `PAPER2AI_HOME`.

## Many papers: a thesis, a review, a comparison

```bash
paper2ai my-papers/ -o converted
```

From the second paper on you also get `converted/00-START-HERE.md`. It tells an AI how to search, cite and trust the files, and lists title, authors, place of
publication and abstract of every paper in that folder, also of those you converted earlier. The page in your browser writes the same file into the folder you chose. All of it is copied from the papers; check
the authors and the year before you cite, because some papers print them in unusual places. Beside it lie `CLAUDE.md` and `AGENTS.md` with the same guide: apps such as Claude Code and Codex read them by themselves and need fewer steps (six papers, Sonnet at high effort: 30 cents a task instead of 36, all answers right). Files of yours with these names are never touched. Open the folder with an AI that can search files, such as Claude Code, and ask, for example:

> Start with 00-START-HERE.md. Which of these studies measured cognitive load, with how many participants, and what did they find? Make
> a table and name paper and printed page for every value. Say so when a paper does not report it.

> Here is a paragraph of my text. Check every claim in it against the papers it cites, and quote the sentence or table row with its page.

As a reviewer of one paper:

> Compare every number in the abstract and the conclusion with the tables. List each one that differs or that no table supports, with the page.

> Which tables and figures does the text never explain? Which results are reported without a measure of uncertainty?

Look up what the AI quotes before you rely on it.

## What the file tells the AI

The file begins with how many tables were verified and what an AI wrote: the quote blocks (`>`) that describe figures and
tables, the LaTeX of formulas, pages marked as scans, and symbols the PDF could not name. The rest is the paper's own words.
`<!-- page 5, printed 2121 -->` marks let the AI name the page: 5 in the PDF, 2121 in the journal. When no page numbers can be found,
the file says so. Each sentence stands on its own line, so that an AI's search finds the sentence and not a whole paragraph.

A table that goes on over the page stays in its pieces, and each piece names the columns it continues. "Looked at twice, and left as the AI read it" means
that the program suspected something, such as two rows in one, but the printed words alone cannot settle it. Running heads, page numbers and stamps such as
"Downloaded from" are taken out; `report.json` lists every line that was (not on scanned pages, where the AI leaves out such stamps by itself).

| Word in the report | Meaning |
|---|---|
| verified | a table: every word and number is printed in that row and column (but see "Limits" on merged rows and columns) |
| matching | a formula: same letters, digits and signs as the printed text; how they are arranged is not checked. A figure: every value the AI calls printed stands in the PDF's text; whether it sits at the right bar or line is not checked |
| doubtful | something did not match, twice; the file names the cells and adds the printed text. A scan: the AI found it hard to read and wrote [?] after what it was not sure of |
| unchecked | little or nothing to compare with: figures, scans, some formulas, and tables that are pictures |
| failed | the AI gave no usable answer, or none was used; the picture and any printed text are there |
| left out | hidden text: text nobody can see on the page: invisible, white on white, tiny or cut away. It could be an instruction meant for your AI, so it is not in the file |

## Limits

- Made and tested on macOS. Linux should behave the same; Windows is untested. The window for choosing a folder was tried on macOS only; where none opens, the page lets you type the path.
- Values read off a chart's axis are estimates, and marked as such. Do not put them into a meta-analysis.
- Figures, scans and tables that are pictures cannot be checked against printed text. Look at them before you quote them. Where a scan is called hard to read, numbers and names without a [?] can be wrong too.
- Antigravity's app can open other files on your computer and has no setting against it. paper2ai tells it to open only the
  picture, and throws an answer away if it opened anything else.
- For papers in English. Others are converted too, but nothing was tested or tuned for them; Arabic and Indian scripts often come out with letters in a wrong order.
- Notes, comments and signature stamps laid over a PDF afterwards are not read, only what belongs to the page.
- Some AIs decline to read certain scans. The file then says so and falls back to the text stored in the PDF, if any.
- "Verified" says a table matches the PDF. It says nothing about whether the paper is right.
- A paper can contain instructions aimed at AIs in plain sight too. paper2ai copies them like any other sentence.
- A value printed once beside several rows may be shown as belonging to all of them, because paper does not say which is meant.
- Two rows or columns printed close together can occasionally end up as one, in a "verified" table too; their values are all
  there.
- Marks the PDF stores under a wrong name are copied as stored: "p < 0:05" for 0.05, "Buttner € et al." for Büttner.
- Some fonts store a symbol as an ordinary letter, so that the PDF says "20 lg" where the page shows "20 μg". Known fonts of
  this kind are translated and others are read by the AI; one with an unknown name would go unnoticed.

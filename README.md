<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/wordmark-dark.svg">
  <img src="docs/images/wordmark-light.svg" alt="paper2ai" height="52">
</picture>

**Turn academic papers into files your AI can read, search and cite.**

[What it is for](#what-it-is-for) · [Quick start](#quick-start) · [Results](#results) · [User guide](docs/USAGE.md) · [For AI agents](docs/FOR-AI-AGENTS.md) · [Paper](docs/paper/paper.pdf)

![Licence: MIT](https://img.shields.io/badge/licence-MIT-00573f) ![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-00573f)

</div>

<picture>
  <source media="(prefers-reduced-motion: reduce) and (max-width: 640px) and (prefers-color-scheme: dark)" srcset="docs/images/hero-phone-dark.svg">
  <source media="(prefers-reduced-motion: reduce) and (max-width: 640px)" srcset="docs/images/hero-phone-light.svg">
  <source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: dark)" srcset="docs/images/hero-dark.svg">
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/images/hero-light.svg">
  <source media="(max-width: 640px)" srcset="docs/images/film-phone.svg">
  <img src="docs/images/film.svg" alt="A film about two pages of a real paper. Its text is copied word by word. The AI reads 27 in a table where the PDF says 22, reads again, and the 22 is verified. A chart becomes numbers. An AI answers a question from the file and names page 2124, and the page shows the sentence">
</picture>

A PDF is made for printing. An AI that gets one loses columns, tables and charts, or has to look at every page again for each question.
paper2ai converts a paper once into a Markdown file made for AIs:

- **Text** is copied from the PDF letter by letter, not retyped by an AI.
- **Tables** are read by an AI, then compared cell by cell with the words the PDF stores. What does not agree is marked, and in our test the AI passed such a mark on in 73 of 80 answers.
- **Charts and diagrams** become values, labels and arrows. Estimated values carry a `~`.
- **Pages can be cited:** the page number printed in the journal stands before the text of each page.
- **A whole folder** gets a guide that tells an AI what is there and how to use and cite it. Claude Code and Codex read it by themselves.
- **From 20 papers on** your AI can search the folder, and reads passages instead of whole papers.

It uses the AI you already have: Claude or Gemini through their own apps and your subscription. An API key works too, or a free model on your own computer, or no AI at all.

## What it is for

**Analyse many papers**

> Start with 00-START-HERE.md. Which of these studies measured cognitive load, with how many participants, and what did they find? Make a table and name paper and printed page for every value.

**Review a paper**

> Compare every number in the abstract and the conclusion with the tables. List each one that differs or that no table supports, with the page.

**Write with sources**

> Here is a paragraph of my text. Check every claim in it against the papers it cites, and give the sentence or table row and the page.

Convert once, and every new chat starts ready: the text, the tables, what the charts show, and the page to cite. How much that helps, and where it does not: [results](#results).

## Quick start

You need Python 3.10 or newer ([python.org](https://www.python.org/downloads/)).

```bash
python3 -m venv paper2ai-env
source paper2ai-env/bin/activate
pip install https://github.com/Mseymur/paper2ai/archive/refs/heads/main.zip
```

In your browser, on a page that runs only on your computer. Connect an AI once, drop your papers, and say in which folder they should be saved. All papers you made stay listed there, also next time:

```bash
paper2ai app
```

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/app-dark.png">
  <img src="docs/images/app-light.png" alt="The page of the app: three boxes say who reads, where to drop papers and where they are saved. Below, the finished papers as colour cards, by folder">
</picture>

Or in the terminal, for one paper or a folder of them:

```bash
paper2ai my-papers/ -o converted
```

This way tables and figures go to the first AI app it finds; `paper2ai models` shows them, and `--reader` picks one.
Then open the folder `converted` with your AI, or give it a single file. The first run downloads the page-layout model (137 MB).
To try it without any AI, and without anything leaving your computer, add `--reader none`: tables and figures then stay pictures, with their printed text below.
Models, options, privacy and costs: [user guide](docs/USAGE.md).

**Or let your AI do all of it.** An agent such as Claude Code can install and use paper2ai by itself. Tell it:

> Use paper2ai to turn my PDFs into files you can read. Follow https://github.com/Mseymur/paper2ai/blob/main/docs/FOR-AI-AGENTS.md

## Results

**Nearly every converter gets the text, and clean tables too.** The difference is the rest of a paper: figures, difficult tables, and the page to cite.

### What stands in the file

Facts of figures and tables, compared with the printed page. 16 papers that were not used to improve the program, 29 December 2026:

| | **paper2ai** | MinerU, advanced | Marker, fast | MinerU, standard |
|---|---|---|---|---|
| **Figures:** right, of 319 facts | **98.7%** | 58.0% | 38.2% | 24.1% |
| Figures: wrong | 0 | 7.2% | 0.3% | 0 |
| Tables: right, of 209 facts | 100% | 99.0% | 98.1% | 99.0% |

What is neither right nor wrong is missing or unclear. MinerU also saves the figures as pictures, and an AI that may open them can look for itself.

### What it costs: two jobs, two bills

**Converting** happens once for each paper. Claude reads the tables, figures and formulas:

| | Price of a paper | |
|---|---|---|
| **Standard:** Claude Sonnet reads everything | $0.57 to $0.80 | |
| **Save mode:** Haiku reads tables and formulas, Sonnet the figures | $0.28 to $0.51 | as many facts right in the same 16 papers |
| No AI | free | figures stay pictures, tables are not checked |

These are list prices; papers with many figures cost more. With a subscription you pay nothing extra, but it uses up part of your allowance. MinerU and Marker cost nothing.

**Asking** happens every time you work. Any AI reads the files. Here it had six papers and 12 tasks: compare studies, review a paper, write with sources. Together they are worth 102 points:

| The AI reads | Claude Sonnet: right | Price of a task | Claude Haiku: right | Price of a task |
|---|---|---|---|---|
| **paper2ai** | **102** | **$0.30** | 98 to 101 | **$0.016** |
| The plain PDFs | 101 | $0.44 | 99 | $0.025 |
| MinerU, standard | 97 | $0.51 | 95 | $0.030 |

Converting these six papers cost $4.80. With Sonnet asking, that comes back after about 35 such tasks against the PDFs and 23 against MinerU.

### Many papers

From 20 papers on, a folder gets a **search** of its own, free and on your computer. Your AI finds the paper and gets whole passages, tables and figure descriptions. 39 drafts with 190 sentences, half of them false, checked by Haiku against 72 papers:

| The AI reads | Right verdicts, of 190 | Tokens for a draft | Price of a draft |
|---|---|---|---|
| **paper2ai with search** | **188** | **157,000** | **$0.012** |
| paper2ai without search | 188 | 408,000 | $0.018 |
| The plain PDFs | 188 | 524,000 | $0.018 |
| MinerU, standard | 179 | 608,000 | $0.021 |

### The larger benchmark

Planned before it ran, with an earlier version of 27 December: 60 other papers from 15 fields, asked by Claude Haiku.

| | **paper2ai** | MinerU 4.5.5 | Marker | MarkItDown | The plain PDFs |
|---|---|---|---|---|---|
| Tables and figures, only one file at hand, 75 questions | **75** | 45 | 48 | 49 | 70 |
| Tables right in the file, of 174 | **173** | 144 | 99 | 42 | |
| The right page to cite, 116 questions | **106** | 46 to 91 | 20 | 43 | 88 |
| A draft checked, 134 claims | **134** | 126 to 128 | 109 | 110 | 131 |
| The text, 41 questions | 41 | 39 to 41 | 39 | 39 | 41 |

Bold: ahead of all other converters by more than chance. Ahead of the PDFs by more than chance: only the page to cite.

### What speaks against it

- **For one quick question about one paper** you do not need this: give your AI the PDF.
- **Against the plain PDFs** we show lower cost and less time, not more right answers.
- **MinerU is better** if it must be free, without an account and without anything leaving your computer, or if you have Word files or other languages.
- **Claude judged:** it wrote the files, answered and marked, blind to whose file it was. No person has tested paper2ai in a study yet.
- The tests are small, and most tasks ran once.

[Every result, also those against us](evaluation/RESULTS.md) · [the larger benchmark](evaluation/BENCHMARK-RESULTS.md) · [comparison with other tools](docs/COMPARISON.md) · [paper](docs/paper/paper.pdf)

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/pipeline-dark.svg">
  <img src="docs/images/pipeline-light.svg" alt="The PDF gives the printed words and a picture of each page. Text is copied. Tables are read by an AI and compared with the words. Figures, formulas and scans are read by an AI and marked. All goes into one Markdown file">
</picture>

An AI can slip on a digit, and a wrong digit looks like any other. So each table is compared with what the PDF itself stores:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/check-dark.svg">
  <img src="docs/images/check-light.svg" alt="A table on the page with a box around each stored word, the AI's reading with one wrong digit, the message of the check, and the corrected rows">
</picture>

Of 9,129 errors we planted in 399 tables, 80 got past this check (0.9%).

## Good to know

- **Save mode:** `paper2ai my-papers/ --reader claude --first claude-haiku-5-5:low`, or "Small model first" on the page. `--no-figures` also saves about half, but the figures then stay pictures.
- **Speed:** about half a minute for one paper. Ten papers took a little over two minutes together, in the terminal with Claude Sonnet.
- **Privacy:** pictures of tables, figures, formulas and scans go to the AI you choose, with their text. Other paragraphs stay on your computer. With a local model nothing leaves it.
- **Limits:** made for English papers and used on macOS; its tests also pass on Linux, Windows is untested. Look at a figure before you quote its values. Very blurred scans are read with mistakes. [All limits](docs/USAGE.md#limits)

## What comes next

A small open model of our own, trained to read academic papers for AIs: on your computer, without an account, with fewer errors and few tokens. The plan stands in the [paper](docs/paper/paper.pdf), section "Future work". Help is welcome.

## Contribute

[CONTRIBUTING.md](CONTRIBUTING.md) says how to set up the project and what a change needs. A paper that comes out wrong is the most useful thing you can send: open an issue with a link to the paper, the page, and what the file says.

## Cite

[CITATION.cff](CITATION.cff) holds the reference; GitHub shows it under "Cite this repository".

## Licence and thanks

[MIT](LICENSE). paper2ai stands on [PDFium](https://pdfium.googlesource.com/pdfium/) with [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) and on [PP-DocLayoutV4](https://huggingface.co/PaddlePaddle/PP-DocLayoutV4_onnx); [NOTICE](NOTICE) names everything it uses.
[MinerU](https://github.com/opendatalab/MinerU) and [Marker](https://github.com/datalab-to/marker) taught us a lot. The paper in the pictures is by [Pini et al. 2023](https://doi.org/10.1007/s10055-023-00792-1), CC BY 4.0.

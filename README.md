<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/wordmark-dark.svg">
  <img src="docs/images/wordmark-light.svg" alt="paper2ai" height="52">
</picture>

**Your AI reads papers better when they are written for it.**<br>
Turn academic PDFs into files that Claude, ChatGPT and Gemini can read, search and cite.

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

**PDFs are made for printers. paper2ai makes papers for AIs.**

Give an AI a PDF, and it has to fight through columns, broken tables and charts again for every question. paper2ai reads the paper **once**, properly, and writes one clean file. From then on every AI, every chat and every question starts from there.

| **99%** | **98%** | **40% fewer tokens** | **30% cheaper** |
|---|---|---|---|
| of the facts in figures stand right in our file. The best other converter: 45% | of the questions answered right by Claude Sonnet from our files | for a question than with the plain PDF \*, in little more than half the time | for a research task than with the plain PDF \*, with 102 of 102 points |

\* Plain PDF: you give the PDF straight to the AI and ask your questions, without converting it first.<br>
Claude Sonnet 5.6 at high effort, tested against MinerU, Marker, MarkItDown and the plain PDFs. [How, and where we do not win](#results).

**What you get**

- **Charts and diagrams in words and numbers:** values, labels, arrows. Estimated values carry a `~`.
- **Tables you can trust:** read by an AI, then compared cell by cell with the words the PDF stores. What does not agree is marked.
- **The paper's own words,** copied letter by letter, never retyped by an AI.
- **Pages you can cite:** the page number printed in the journal stands before the text of each page.
- **A folder that explains itself:** a guide tells your AI what is there and how to use and cite it. From 20 papers on, it can search them too.

It uses the AI you already have: Claude, Gemini or ChatGPT through their own apps and your subscription. An API key works too, or a free model on your own computer. [Even without any AI](#even-without-any-ai) it is free, private and holds up against the other converters.

## Built for how researchers work

**Analyse many papers**

> Which of these studies measured cognitive load, with how many participants, and what did they find? Make a table and name paper and printed page for every value.

**Review a paper**

> Compare every number in the abstract and the conclusion with the tables. List each one that differs or that no table supports, with the page.

**Write with sources**

> Here is a paragraph of my text. Check every claim in it against the papers it cites, and give the sentence or table row and the page.

A wrong number in a review is worse than a missing one. So paper2ai marks what it is not sure of, calls an estimate an estimate, and gives your AI the page to cite, so that you can look it up in seconds.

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
  <img src="docs/images/app-light.png" alt="The page of the app: three boxes say which AI converts, where to drop papers and where they are saved. Below, the finished papers as colour cards, by folder">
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

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/files-dark.svg">
  <img src="docs/images/files-light.svg" alt="Two bar charts. Facts of figures right in the file: paper2ai 98.8%, MinerU advanced 45.3%, Marker 29.9%, MinerU standard 23.3%. Questions about figures that the file alone can answer: paper2ai 98.6%, MinerU advanced 43.2%, Marker 12.2%, MinerU standard 10.8%">
</picture>

**The line-up.** 20 papers, 420 pages, December 2026. Every program ran unchanged, as its maker offers it, on the same laptop:

| | Settings we ran | Who reads the paper |
|---|---|---|
| **paper2ai** | standard; also without any AI | Claude Sonnet, through its app |
| **MinerU** 4.5.5 | standard and advanced | its own models, on the computer |
| **Marker** 2.2.1 | fast, its default on a Mac | its own models, on the computer |
| **MarkItDown** 0.1.10 | default | no AI |
| **The plain PDFs** \* | no converter: the PDF goes straight to the AI, which you then ask | |

### 1. Is it in the file?

We listed the facts of 24 figures and 17 tables from the printed page and looked for each one in the files:

| | **paper2ai** | MinerU, advanced | Marker | MinerU, standard |
|---|---|---|---|---|
| **Figures:** right, of 331 facts | **98.8%** | 45.3% | 29.9% | 23.3% |
| Figures: wrong | **0** | 7.9% | 0 | 0 |
| Tables: right, of 237 facts | 100% | 99.6% | 99.6% | 99.6% |
| **Questions about figures that the file alone can answer,** of 74 | **98.6%** | 43.2% | 12.2% | 10.8% |

Clean tables and running text: everybody gets them. **Figures are where papers get lost.** MinerU also saves them as pictures, for an AI that can open pictures.

### 2. Does your AI answer better?

117 questions about these papers, from "find this value" to "does the figure support the claim?". Here the AI had more than the file: it could also open the pictures of the figures that a program saves, and the pages of a PDF.

| The AI reads | **Claude Sonnet, high:** right | Tokens | Seconds | **Claude Haiku, low:** right | Tokens | Seconds |
|---|---|---|---|---|---|---|
| **paper2ai** | **98.3%** | **65,000** | **8.1** | **91.5%** | **56,000** | **5.7** |
| MinerU, advanced | 98.3% | 105,000 | 11.8 | 68.4% | 95,000 | 7.5 |
| *paper2ai without any AI, free* | 97.4% | 84,000 | 10.2 | 78.6% | 74,000 | 7.2 |
| The plain PDFs \* | 96.6% | 116,000 | 14.6 | 74.4% | 94,000 | 11.2 |
| MinerU, standard | 94.9% | 104,000 | 11.8 | 69.2% | 97,000 | 8.5 |
| MarkItDown (saves no pictures) | 52.1% | 83,000 | 9.6 | 49.6% | 81,000 | 7.3 |
| Marker (saves no pictures) | 51.3% | 80,000 | 10.3 | 44.4% | 90,000 | 6.9 |

Tokens and seconds are for one question.

- **MinerU's 98% are Sonnet's eyes, not MinerU's file.** For 79 of the 82 questions about figures Sonnet had opened pictures and looked for itself; with paper2ai for 36. Marker and MarkItDown save no pictures, and there Sonnet drops to about half.
- **With paper2ai the answer already stands in the text.** So Sonnet is as right, with some 40% fewer tokens, and sooner.
- **With a small, cheap AI the file decides:** 17 points ahead of the PDFs (95% interval 10 to 24), 22 ahead of MinerU (14 to 31).

### Even without any AI

`--reader none` costs nothing, needs no account, and no part of a paper leaves your computer. Against the other free converters on the same terms:

| Free, on your computer | Sonnet's answers right | Haiku's answers right | Lines of text exactly as printed ¹ | Printed page numbers | Ten papers |
|---|---|---|---|---|---|
| **paper2ai without AI** | 97.4% | **78.6%** | **98.6%** | **yes** | 35 s |
| MinerU, advanced | **98.3%** | 68.4% | 94.3% | no | 1,223 s |
| MinerU, standard | 94.9% | 69.2% | 94.0% | no | 265 s |
| MarkItDown | 52.1% | 49.6% | 84.6% | no | **23 s** |
| Marker | 51.3% | 44.4% | 94.3% | no | 48 s |

Figures then stay pictures beside the file, so Sonnet looks at them itself, as it does with MinerU; tables are lined up as printed but not checked. With Haiku the lead is 9 to 10 points over MinerU (0 to 20) and about 30 over the other two. In a larger test with 72 papers we were level with MinerU (74% against 70 and 71%).

¹ 46,207 printed lines of 72 papers, compared letter for letter without an AI. Most of the others are there too, but written differently, often a formula or an accent.

### 3. Does it do real work?

Compare studies, review a paper, write with sources: six more papers, 12 tasks worth 102 points.

| The AI reads | Claude Sonnet | Price of a task | Claude Haiku | Price of a task |
|---|---|---|---|---|
| **paper2ai** | **102** | **$0.30** | 98 to 101 | **$0.016** |
| The plain PDFs | 101 | $0.44 | 99 | $0.025 |
| MinerU, standard | 97 | $0.51 | 95 | $0.030 |

**And in a big folder?** From 20 papers on, your AI gets a search. Checking a draft against a library of 72 papers, Haiku read 157,000 tokens instead of 524,000 with the PDFs, in 23 seconds instead of 86, with as many right verdicts (188 of 190).

### 4. What does it cost?

**Converting** happens once for each paper. **Asking** happens every time you work, and that is where it pays back.

| Converting | Price of a paper | Ten papers together |
|---|---|---|
| **paper2ai, standard:** Claude Sonnet reads everything | $0.57 to $0.80 | 140 s |
| **paper2ai, save mode:** Haiku reads tables and formulas, Sonnet the figures; as many facts right in our test | $0.28 to $0.51 | |
| paper2ai without any AI: figures stay pictures, tables are not checked | free | 35 s |
| MinerU, standard / advanced | free | 265 s / 1,223 s |
| Marker / MarkItDown | free | 48 s / 23 s |

List prices. With a subscription you pay nothing extra, but it uses up part of your allowance. The six papers of test 3 cost $4.80 to convert; with Sonnet asking, that comes back after about 35 such tasks against the PDFs.

### Where we do not win

- **One quick question about one paper?** Just give your AI the PDF.
- **Free, private, no account, Word files, other languages?** [MinerU](https://github.com/opendatalab/MinerU) is better. In a hurry? [Marker](https://github.com/datalab-to/marker) and MarkItDown are faster.
- **With a strong AI that may open pictures** the lead in right answers is small or none.
- **How to read these numbers.** 82 of the 117 questions are about figures, our strength. Ten of the 20 papers helped us to improve paper2ai; on the ten it had never seen, 98.4% of the figure facts were right, and Haiku answered 55 of 58 questions (PDFs and MinerU 43). The tests are small. Claude converted, answered and judged, without knowing whose file it was. No person has tested paper2ai in a study yet. We build it, so check us.

[All numbers, also from larger tests](evaluation/RESULTS.md) · [an earlier benchmark, planned before it ran](evaluation/BENCHMARK-RESULTS.md) · [comparison with other tools](docs/COMPARISON.md) · [paper](docs/paper/paper.pdf)

## What we worked on last

- **Figures are read whole.** Large figures and those with many parts are no longer cut or missed.
- **A new search** finds the right paper first and hands your AI whole passages, tables and figure descriptions in one step.
- **A guide in every folder** that Claude Code and Codex read by themselves. With Sonnet a task costs 17% less with it.
- **Faster:** ten papers take 140 seconds instead of 335, with the same files byte for byte.
- **Save mode** gives the figures to the strong model at once: a third to a half cheaper than the standard, with as many facts right.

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

- **Save mode:** `paper2ai my-papers/ --reader claude --first claude-haiku-5-5:low`, or "Save mode" on the page. `--no-figures` also saves about half, but the figures then stay pictures.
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

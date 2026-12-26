<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/wordmark-dark.svg">
  <img src="docs/images/wordmark-light.svg" alt="paper2ai" height="64">
</picture>

**Turn academic papers into files your AI can read, search and cite.**

[What it is for](#what-it-is-for) · [Quick start](#quick-start) · [Results](#results) · [User guide](docs/USAGE.md) · [Paper](docs/paper/paper.pdf)

![Licence: MIT](https://img.shields.io/badge/licence-MIT-257de0) ![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-257de0)

</div>

<picture>
  <source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="docs/images/hero-phone-dark.svg">
  <source media="(max-width: 640px)" srcset="docs/images/hero-phone-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/hero-dark.svg">
  <img src="docs/images/hero-light.svg" alt="Two pages of a real paper, with a table, two columns of text and a chart. Their words become lines of a file that an AI reads, with the printed page numbers. The AI answers a question from it and names pages 2124 and 2125">
</picture>

A PDF is made for printing. An AI that gets one loses columns, tables and charts, or has to look at every page again for each question.
paper2ai converts a paper once into a Markdown file made for AIs:

- **Text** is copied from the PDF letter by letter, not retyped by an AI.
- **Tables** are read by an AI, then compared cell by cell with the words the PDF stores. What does not agree is marked, and in our test the AI passed such a mark on in 73 of 80 answers.
- **Charts and diagrams** become values, labels and arrows. Estimated values carry a `~`.
- **Pages can be cited:** the page number printed in the journal stands before the text of each page.
- **A whole library** gets one first file that tells an AI what is there and how to search, cite and trust it.

It uses the AI you already have: Claude or Gemini through their own apps and your subscription, without an API key, or a free model on your own computer.

## What it is for

**Analyse many papers**

> Start with 00-START-HERE.md. Which of these studies measured cognitive load, with how many participants, and what did they find? Make a table and name paper and printed page for every value.

**Review a paper**

> Compare every number in the abstract and the conclusion with the tables. List each one that differs or that no table supports, with the page.

**Write with sources**

> Here is a paragraph of my text. Check every claim in it against the papers it cites, and give the sentence or table row and the page.

How much it helps, measured with a library of 107 papers: an AI finds and checks things **as accurately as with the PDFs, in half to two thirds of the time**. Checking a paragraph with five cited claims took 38 to 44% fewer tokens and cost 21 to 25% less, the conversion (about $0.40 a paper) not counted. With free converters, questions about figures mostly went wrong.

For one table in one paper you do not need this: a strong AI reads it from the PDF just as well.

## Quick start

You need Python 3.10 or newer ([python.org](https://www.python.org/downloads/)).

```bash
python3 -m venv paper2ai-env
source paper2ai-env/bin/activate
pip install https://github.com/Mseymur/paper2ai/archive/refs/heads/main.zip
```

In your browser, on a page that runs only on your computer. It shows which AIs are ready and helps you sign in:

```bash
paper2ai app
```

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/app-dark.png">
  <img src="docs/images/app-light.png" alt="The page of the app: an area to drop papers, what leaves the computer, and two finished papers with buttons to copy the text or save all papers in one folder">
</picture>

Or in the terminal, for one paper or a folder of them:

```bash
paper2ai my-papers/ -o converted
```

Then open the folder `converted` with your AI, or give it a single file. The first run downloads the page-layout model (137 MB).
To try it without any AI, and without anything leaving your computer, add `--reader none`: tables and figures then stay pictures, with their printed text below.
Models, options, privacy and costs: [user guide](docs/USAGE.md).

## Results

**A library of 107 papers, 165 questions**, asked one by one of an AI that searches the folder:

| Right answers | Claude Sonnet 5.6 | Claude Haiku 5.5 | on 20 questions about figures (Haiku) | seconds a question (Haiku) |
|---|---|---|---|---|
| **paper2ai** | **165** | **159** | **20** | **9.8** |
| The PDFs | **165** | 156 | 13 | 20.1 |
| MarkItDown | 149 | 142 | 5 | 14.7 |
| Marker, `fast` | 144 | 138 | 4 | 12.5 |

**Tables of papers nobody had opened before.** Right means that nothing in the table would mislead you. "Silent errors" are wrong tables that the file does not mark.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/tables-dark.svg">
  <img src="docs/images/tables-light.svg" alt="Right tables in two tests. paper2ai with Claude Sonnet 94.3% and 99.4%, with Claude Haiku 93.8% and 97.7%, the PDF given to Claude Sonnet 98.3% and 99.4%, MinerU 4.4.6 86.4% and 78.6%, Marker 2.2.1 51.1% and 50.3%, MarkItDown 0.1.10 11.4% and 18.5%">
</picture>

**A public benchmark** (olmOCR-bench, 118 pages) marks more strictly, by exact wording: 89.4% of the table tests passed, MinerU 4.5.4 80.9%, Marker 2.2.1 69.1%.

**What these numbers do not say**

- An AI judged the tables in the picture above, and all their papers come from arXiv; by a strict count without a judge our lead over MinerU is not certain.
- MinerU and Marker use small models of their own on your computer, for free; ours sends pictures to a large one.
- They have larger modes that we could not run. They also leave out page headers better, and Marker is far faster.
- The page to cite was our weak point: checking 16 paragraphs, Claude Sonnet named the right page 47 of 54 times with our files and 52 times with the PDFs. We repaired the main cause, and with the same paragraphs it is now 54. That is not a clean score.

How everything was measured, with all that went wrong: [results](evaluation/RESULTS.md), [comparison and prices](docs/COMPARISON.md), [paper](docs/paper/paper.pdf).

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

- **Cost:** about $0.40 a paper at list prices. With a subscription you pay nothing extra, but it uses up part of your allowance. `--no-figures` halves it.
- **Privacy:** pictures of tables, figures, formulas and scans go to the AI you choose, with their text. Other paragraphs stay on your computer. With a local model nothing leaves it.
- **Limits:** made for English papers and tested on macOS; Linux and Windows are untested. Look at a figure before you quote its values. Very blurred scans are read with mistakes. [All limits](docs/USAGE.md#limits)

## What comes next

A small open model of our own, trained to read academic papers for AIs: on your computer, without an account, with fewer errors and few tokens. The plan stands in the [paper](docs/paper/paper.pdf), section "Future work". Help is welcome.

## Contribute

[CONTRIBUTING.md](CONTRIBUTING.md) says how to set up the project and what a change needs. A paper that comes out wrong is the most useful thing you can send: open an issue with a link to the paper, the page, and what the file says.

## Cite

[CITATION.cff](CITATION.cff) holds the reference; GitHub shows it under "Cite this repository".

## Licence and thanks

[MIT](LICENSE). paper2ai stands on [PDFium](https://pdfium.googlesource.com/pdfium/) with [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) and on [PP-DocLayoutV4](https://huggingface.co/PaddlePaddle/PP-DocLayoutV4_onnx); [NOTICE](NOTICE) names everything it uses.
[MinerU](https://github.com/opendatalab/MinerU) and [Marker](https://github.com/datalab-to/marker) taught us a lot. The paper in the pictures is by [Pini et al. 2023](https://doi.org/10.1007/s10055-023-00792-1), CC BY 4.0.

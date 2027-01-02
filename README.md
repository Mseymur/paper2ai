<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/wordmark-dark.svg">
  <img src="docs/images/wordmark-light.svg" alt="paper2ai" height="52">
</picture>

**Your AI reads papers better when they are written for it.**<br>
Turn academic PDFs into files that Claude, ChatGPT and Gemini can read, search and cite.

[For researchers](#built-for-how-researchers-work) · [Quick start](#quick-start) · [Results](#results) · [User guide](docs/USAGE.md) · [For AI agents](docs/FOR-AI-AGENTS.md) · Paper: coming soon

**[Read the story behind paper2ai](https://www.mseymur.com/projects/paper2ai)** on my website. Designed and made by [Seymur Mammadov](https://www.mseymur.com).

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

| Converting: how fast | Converted file: how good | Asking: right answers | Asking: price of a right answer |
|---|---|---|---|
| **140 seconds** | **99%** | **94% and 98%** | **40% cheaper** |
| for ten papers. The app is free; the AI's work is worth about $0.28 to $0.80 a paper [\*\*](#price), once. Without an AI 35 seconds and $0 | of the facts in figures arrive right in the Markdown file. The best other converter: 45% | from that one file, by Claude Sonnet (high effort) and Claude Opus. The best other converter: 64% and 65% | than with the best other converter, with Sonnet |

Against the plain PDF \*, Sonnet needs 40% fewer tokens for a question in a folder of papers, and a research task costs 30% less.<br>
\* Plain PDF: you give the PDF straight to the AI and ask your questions, without converting it first.<br>
[\*\*](#price) An estimate, not a bill: paper2ai costs nothing, and with a Claude, ChatGPT or Google plan you pay nothing extra. [What it means](#price).<br>
Tested against MinerU, Marker, MarkItDown and the plain PDFs. [What each number means, and where we do not win](#results).

**What you get**

- **Charts and diagrams in words and numbers:** values, labels, arrows. Estimated values carry a `~`.
- **Tables you can trust:** read by an AI, then compared cell by cell with the words the PDF stores. What does not agree is marked.
- **The paper's own words,** copied letter by letter, never retyped by an AI.
- **Pages you can cite:** the page number printed in the journal stands before the text of each page.
- **A folder that explains itself:** a guide tells your AI what is there and how to use and cite it. From 20 papers on, it can search them too.

**It uses the AI you already pay for.** Sign in once with your Claude, ChatGPT or Google account, and there is no API key and no bill for each paper. An API key works too, or a free model on your own computer. [Even without any AI](#2-correctness-of-the-file-is-it-the-same-as-on-the-page) it is free, private and holds up against the other converters.

## Built for how researchers work

**Analyse many papers**

> Which of these studies measured cognitive load, with how many participants, and what did they find? Make a table and name paper and printed page for every value.

**Review a paper**

> Compare every number in the abstract and the conclusion with the tables. List each one that differs or that no table supports, with the page.

**Write with sources**

> Here is a paragraph of my text. Check every claim in it against the papers it cites, and give the sentence or table row and the page.

A wrong number in a review is worse than a missing one. So paper2ai marks what it is not sure of, calls an estimate an estimate, and gives your AI the page to cite, so that you can look it up in seconds.

## Quick start

**1. An AI you are signed in to.** paper2ai works through the terminal app of the AI you have, under your own account. One of them is enough:

| Your AI | Its terminal app | Plan you need |
|---|---|---|
| Claude | [Claude Code](https://claude.com/claude-code) | a paid one, such as Pro or Max; the free plan does not include it |
| ChatGPT | [Codex](https://github.com/openai/codex) | a paid one, such as Plus or Pro |
| Gemini | [Antigravity](https://antigravity.google) | a free Google account works; paid plans allow more |

Install the app of your AI. Then press "Sign in" on the page of paper2ai: the company's own page opens, you log in as always, and that is all. No key to create, to copy or to pay for. What paper2ai reads counts towards the usage limits of your plan.
No plan? Use an API key, a free model on your own computer, or no AI at all.

**2. paper2ai.** Which computer do you have?

<details open>
<summary><b>Mac</b></summary>

1. Press Command and Space, type `Terminal`, and press Return.
2. Paste this line and press Return:

```bash
curl -fsSL https://raw.githubusercontent.com/Mseymur/paper2ai/main/install.sh | sh
```

If your Mac asks whether Terminal or paper2ai may use your Documents or Desktop folder, allow it: your papers are saved there.

</details>

<details>
<summary><b>Windows</b></summary>

1. Press the Windows key, type `PowerShell`, and press Enter.
2. Paste this line and press Enter:

```powershell
irm https://raw.githubusercontent.com/Mseymur/paper2ai/main/install.ps1 | iex
```

</details>

<details>
<summary><b>Linux</b></summary>

Paste this line into a terminal:

```bash
curl -fsSL https://raw.githubusercontent.com/Mseymur/paper2ai/main/install.sh | sh
```

</details>

<details>
<summary><b>Let your AI install it</b></summary>

Paste this into Claude Code, Codex or Antigravity. It asks you what it needs to know, and shows you the app at the end:

```text
Install paper2ai on this computer for me. Read https://github.com/Mseymur/paper2ai/blob/main/docs/FOR-AI-AGENTS.md and follow "Install the app for a person". Ask me before you start, and show me at the end how to open it.
```

</details>

<details>
<summary><b>You downloaded the ZIP?</b></summary>

Unpack it and double-click **Start on Mac** or **Start on Windows**. Your computer may warn you, because the file comes from the internet and we have not paid Apple or Microsoft to be known there. On a Mac, open System Settings, Privacy & Security, and press "Open Anyway"; on Windows, press "More info", then "Run anyway". The line above avoids this.

</details>

After a minute or two the page of paper2ai opens, and so does your new folder:

```text
Documents / paper2ai
   paper2ai        double-click it to open the app
   My papers       everything you convert
```

**To open paper2ai every time after that,** double-click **paper2ai** in that folder or on your desktop. Or search for it: Command and Space on a Mac, the Windows key on Windows, then type `paper2ai`. On Linux it stands among your programs.

Closed the tab by accident? Open it the same way: your page comes back. "Quit" at the top of the page closes the program. To update, quit it and paste the line once more.

**3. Go.** Connect your AI and drop your papers. They are saved in **My papers**, or in any other folder you choose on the page.

<details>
<summary><b>With Python, for people who like the terminal</b></summary>

You need Python 3.10 or newer ([python.org](https://www.python.org/downloads/)).

```bash
python3 -m venv paper2ai-env
source paper2ai-env/bin/activate
pip install https://github.com/Mseymur/paper2ai/archive/refs/heads/main.zip
```

`paper2ai app` opens the page in your browser; it runs only on your computer. `paper2ai icon` puts the icon there.

</details>

All papers you made stay listed on the page, also next time:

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

**Or let your AI convert them too.** An agent such as Claude Code can use paper2ai by itself. Tell it:

> Use paper2ai to turn my PDFs into files you can read. Follow https://github.com/Mseymur/paper2ai/blob/main/docs/FOR-AI-AGENTS.md

## Results

**What a researcher wants to know, at a glance.** Three different things are measured:

- **Converting:** the PDF becomes a Markdown file. Once for each paper.
- **Correctness:** is what stands in the file the same as on the printed page? Nobody asks a question here.
- **Asking:** your AI answers from that one file alone, every time you work. Here Claude Sonnet at high effort, 117 questions about 20 papers.

| | **paper2ai** | MinerU, advanced | MinerU, standard | Marker | MarkItDown |
|---|---|---|---|---|---|
| **CONVERTING** | | | | | |
| Time for ten papers | 140 s | 1,223 s | 265 s | 48 s | **23 s** |
| Price of the app | free | free | free | free | free |
| Estimated AI use for a paper [\*\*](#price) | $0.28 to $0.80, or $0 without an AI | $0 | $0 | $0 | $0 |
| **CORRECTNESS** | | | | | |
| Figures right in the file | **98.8%** | 45.3% | 23.3% | 29.9% | – |
| Tables right in the file | **100%** | 99.6% | 99.6% | 99.6% | – |
| Text exactly as printed | **98.6%** | 94.3% | 94.0% | 94.3% | 84.6% |
| **ASKING** | | | | | |
| Right answers | **94.0%** | 64.1% | 47.0% | 52.1% | 53.0% |
| Wrong answers, of 117 | **0** | 3 | 1 | 2 | 1 |
| Right page to cite | **85%** | 14% | 15% | 47% | 68% |
| Estimated AI use for 100 right answers [\*\*](#price) | **$4.73** | $7.78 | $10.47 | $9.33 | $7.74 |
| Tokens for a question | **49,000** | 55,000 | 56,000 | 60,000 | 53,000 |
| Time for an answer | **7.4 s** | 9.7 s | 9.0 s | 9.0 s | 8.4 s |

<a id="price"></a>
**\*\* What the dollars mean: you do not pay them to us.** paper2ai is free and open source, with nothing to buy. The dollars are an estimate of how much work your AI does:

- **With a plan** (Claude, ChatGPT or Google): **no money is taken.** The work counts towards the limits of your plan, so fewer dollars mean that it lasts longer.
- **Without any AI:** $0.
- **Only with an API key of your own** do you really pay about this amount, to the company of the AI.

Why not just tokens? They are not all worth the same: a token of Claude Haiku costs about a twentieth of one of Claude Sonnet, and a token read again about a tenth of a new one. So we give what the same work costs at the list prices of the API.

– not measured. Time, correctness and answers: paper2ai in its standard mode ($0.57 to $0.80); save mode costs $0.28 to $0.51. Figures and tables: facts, such as a value or a label. An answer that is not right is mostly "not found", which is why wrong answers are few everywhere.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/files-dark.svg">
  <img src="docs/images/files-light.svg" alt="Two separate measurements. Correctness of the file, facts of figures that are right: paper2ai 98.8%, MinerU advanced 45.3%, Marker 29.9%, MinerU standard 23.3%, MarkItDown not measured. Asking, right answers of Claude Sonnet from the one file alone: paper2ai 94.0%, MinerU advanced 64.1%, MarkItDown 53.0%, Marker 52.1%, MinerU standard 47.0%">
</picture>

### 1. Converting: what it takes to make the file

*Once for each paper. All of these programs are free; the dollars are the AI's work at list prices. The time is for ten papers together, on one laptop.*

| Converter | AI that converts | Estimated AI use for a paper [\*\*](#price) | Tokens for a paper | Ten papers |
|---|---|---|---|---|
| **paper2ai, standard** | Claude Sonnet 5.6, low effort | $0.57 to $0.80 | 276,000 to 335,000 | 140 s |
| **paper2ai, save mode** | Claude Haiku 5.5 for tables and formulas, Sonnet for figures | $0.28 to $0.51 | Sonnet 112,000 to 240,000, Haiku 112,000 to 195,000 | |
| **paper2ai, without AI** | none | free | 0 | 35 s |
| MinerU 4.5.5, standard | its own models, on the computer | free | | 265 s |
| MinerU 4.5.5, advanced | its own models, on the computer | free | | 1,223 s |
| Marker 2.2.1, fast | its own models, on the computer | free | | 48 s |
| MarkItDown 0.1.10 | none | free | | 23 s |

With a subscription you pay nothing extra for paper2ai, but converting uses up part of your allowance.

### 2. Correctness of the file: is it the same as on the page?

*No question is asked here. We listed facts from the printed page, such as a value, a label or an arrow, and looked for each one in the text of the file. 20 papers with 420 pages, 24 figures and 17 tables.*

| Facts right in the file | **paper2ai, standard** | MinerU, advanced | Marker | MinerU, standard |
|---|---|---|---|---|
| **Figures:** right, of 331 facts | **98.8%** | 45.3% | 29.9% | 23.3% |
| Figures: wrong | **0** | 7.9% | 0 | 0 |
| Figures: missing or unclear | 1.2% | 46.8% | 70.1% | 76.7% |
| **Tables:** right, of 237 facts | 100% | 99.6% | 99.6% | 99.6% |

Clean tables come through with every converter. **Figures are where papers get lost, and only paper2ai brings nearly all of them along.** In save mode as many facts were right as in standard, in the 16 papers where we compared them.

**Without any AI** (`--reader none`: free, no account, nothing leaves your computer while converting), against the other free converters:

| Free converters | **paper2ai without AI** | MinerU, advanced | Marker | MinerU, standard | MarkItDown |
|---|---|---|---|---|---|
| **Text:** lines exactly as printed ¹ | **98.6%** | 94.3% | 94.3% | 94.0% | 84.6% |
| **Tables:** facts right ² | 100% | 100% | 100% | 100% | not measured |
| **Figures:** facts right ² | 38.3% | **38.9%** | 28.9% | 26.8% | not measured |
| Printed page number, to cite | **yes** | no | no | no | no |

¹ 46,207 printed lines of 72 papers, compared letter for letter. Most of the others are there too, but written differently, often a formula or an accent.<br>
² 112 facts of eight tables and 149 facts of figures in ten of the 20 papers. Without an AI tables are lined up as printed: the values are right, but nothing is checked, headings over several columns can lose their place, and a table that is only a picture stays one. Figures stay pictures; what counts here is what their captions, labels and the text say.

### 3. Asking: is the answer right, and what does it take?

*Every time you work. The files are finished; converting is not counted here. The AIs that ask are the ones researchers use: Claude Sonnet 5.6 at high effort and Claude Opus 5.6 at medium effort.*

**One Markdown file, nothing else.** The AI gets the one converted file of a paper: no pictures, no PDF, no other papers. 117 questions about 20 papers, 82 of them about figures:

| Claude Sonnet, high, with the file of | Right | about figures, of 82 | Wrong ³ | Right page ⁴ | 100 right answers | Tokens a question | Seconds |
|---|---|---|---|---|---|---|---|
| **paper2ai** | **94.0%** | **75** | **0** | **85%** | **$4.73** | **49,000** | **7.4** |
| MinerU, advanced | 64.1% | 40 | 3 | 14% | $7.78 | 55,000 | 9.7 |
| MarkItDown | 53.0% | 27 | 1 | 68% | $7.74 | 53,000 | 8.4 |
| Marker | 52.1% | 26 | 2 | 47% | $9.33 | 60,000 | 9.0 |
| MinerU, standard | 47.0% | 20 | 1 | 15% | $10.47 | 56,000 | 9.0 |

The same with Claude Opus:

| Claude Opus, medium, with the file of | Right | about figures, of 82 | Wrong ³ | Right page ⁴ | 100 right answers | Tokens a question | Seconds |
|---|---|---|---|---|---|---|---|
| **paper2ai** | **98.3%** | **80** | **0** | **87%** | **$5.72** | **41,000** | **5.8** |
| MinerU, advanced | 65.0% | 41 | 9 | 24% | $10.05 | 47,000 | 7.1 |
| MarkItDown | 53.0% | 27 | 2 | 78% | $11.72 | 45,000 | 6.0 |
| Marker | 52.1% | 26 | 1 | 69% | $13.17 | 51,000 | 6.7 |
| MinerU, standard | 46.2% | 19 | 1 | 23% | $14.85 | 50,000 | 6.5 |

**30 points ahead of the best other converter with Sonnet** (95% interval: 19 to 41), 33 with Opus (22 to 46). The 35 questions about tables and text were answered right from every file; the figures make the difference. A question that gets no answer still costs money: for 100 right answers you pay about 40% less than with the best other converter. Converting comes on top, once.

³ Two judges said so. The rest is partly right, disputed, or "not found".<br>
⁴ The page of the figure or table that was asked about, counted by a program.

**A folder of papers, with pictures at hand.** The same questions in Claude Code: the AI first has to find the paper, and may open the pictures that a program saves, or the pages of the PDF.

| Claude Sonnet, high, reads | Tokens | Price | Seconds | Looked at pictures itself ⁵ |
|---|---|---|---|---|
| **the files of paper2ai** | **65,000** | **$0.052** | **8.1** | **36 of 82** |
| the files of MinerU, standard | 104,000 | $0.062 | 11.8 | 79 of 82 |
| the files of MinerU, advanced | 105,000 | $0.061 | 11.8 | 79 of 82 |
| the plain PDFs \* | 116,000 | $0.062 | 14.6 | 80 of 82 |

Here the AI makes up for what is missing in a file by reading the charts itself, and pays for it in tokens and time. So 95 to 98% of the answers were right with all four.

⁵ Of the 82 questions about figures: the AI had opened a picture or a page for this question or earlier in the conversation.

**One research task:** compare studies, review a paper, write with sources (12 tasks worth 102 points, six other papers):

| Claude Sonnet, high, reads | Points right, of 102 | Tokens | Price |
|---|---|---|---|
| **the files of paper2ai** | **102** | **207,000** | **$0.30** |
| the plain PDFs \* | 101 | 487,000 | $0.44 |
| the files of MinerU, standard | 97 | 613,000 | $0.51 |

**One draft checked against a large folder:** 39 drafts with 190 sentences, half of them false, and 72 papers. From 20 papers on, your AI gets a search.

| Claude Sonnet, high, reads | Right verdicts, of 190 | Tokens | Price | Seconds |
|---|---|---|---|---|
| **the files of paper2ai, with search** | 187 | **211,000** | **$0.27** | **30** |
| the plain PDFs \* | **190** | 391,000 | $0.31 | 92 |
| the files of MinerU, standard | 189 | 456,000 | $0.37 | 54 |
| the files of Marker | 163 | 430,000 | $0.43 | 66 |

Claude Opus judged all 190 right with paper2ai (version of 28 December), MinerU and the PDFs, and 164 with Marker.

**Does converting pay back?** The six papers of the research tasks cost $4.80 to convert, once. Asking then saves about $0.14 a task against the plain PDFs, so it is paid back after about 35 tasks.

### Where we do not win

- **One quick question about one paper?** Just give your AI the PDF.
- **Free, private, no account, Word files, other languages?** [MinerU](https://github.com/opendatalab/MinerU) is better. In a hurry? [Marker](https://github.com/datalab-to/marker) and MarkItDown are faster.
- **Asking, right answers:** a strong AI that may open pictures can look at a chart itself. MinerU saves the figures as pictures, and with them, or with the PDF, Sonnet and Opus answer about as many questions right as with ours; drafts came out slightly better with the PDFs. They read more tokens for it. [Numbers](evaluation/RESULTS.md)
- **How to read these numbers.** Ten of the 20 papers were used to improve this version; on the other ten 98.4% of the figure facts were right in the file, and from that one file Sonnet answered 91% and Opus 98% of the questions right (MinerU, advanced: 64% and 66%). An earlier repair of how figures are found had been checked on all 20. Every program ran unchanged, as its maker offers it. The tests are small. Claude converted, answered and judged, without knowing whose file it was. No person has tested paper2ai in a study yet. We build it, so check us.

[All numbers, also from larger tests](evaluation/RESULTS.md) · paper: coming soon

## What we worked on last

- **Correctness: figures are read whole.** Large figures and those with many parts are no longer cut or missed.
- **Asking: a new search** finds the right paper first and hands your AI whole passages, tables and figure descriptions in one step.
- **Asking: a guide in every folder** that Claude Code and Codex read by themselves. With Sonnet a task costs about 15% less with it.
- **Converting is faster:** ten papers take 140 seconds instead of 335, with the same files byte for byte.
- **Converting for less:** save mode gives the figures to the strong model at once. It is a third to a half cheaper than the standard, with as many facts right in the file.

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

We planted 9,710 errors in tables of 72 papers: 0.8% got past this check. Only looking whether each number is printed somewhere would have missed 82%.

## Good to know

- **Save mode:** `paper2ai my-papers/ --reader claude --first claude-haiku-5-5:low`, or "Save mode" on the page. `--no-figures` also saves about half, but the figures then stay pictures.
- **Speed:** about half a minute for one paper. Ten papers took a little over two minutes together, in the terminal with Claude Sonnet.
- **Privacy:** pictures of tables, figures, formulas and scans go to the AI you choose, with their text. Other paragraphs stay on your computer. With a local model nothing leaves it.
- **Limits:** made for English papers and used on macOS; its tests also pass on Linux. Look at a figure before you quote its values. Very blurred scans are read with mistakes. [All limits](docs/USAGE.md#limits)

## What comes next

A small open model of our own, trained to read academic papers for AIs: on your computer, without an account, with fewer errors and few tokens. Help is welcome.

**The paper is coming soon.** We are still working on it. It will explain how paper2ai works and how each part was tested. Until then, the methods and all numbers are in the [results](evaluation/RESULTS.md).

## Contribute

[CONTRIBUTING.md](.github/CONTRIBUTING.md) says how to set up the project and what a change needs. A paper that comes out wrong is the most useful thing you can send: open an issue with a link to the paper, the page, and what the file says.

## Cite

[CITATION.cff](CITATION.cff) holds the reference; GitHub shows it under "Cite this repository".

## Licence and thanks

[MIT](LICENSE). paper2ai stands on [PDFium](https://pdfium.googlesource.com/pdfium/) with [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) and on [PP-DocLayoutV4](https://huggingface.co/PaddlePaddle/PP-DocLayoutV4_onnx); [NOTICE](NOTICE) names everything it uses.
[MinerU](https://github.com/opendatalab/MinerU) and [Marker](https://github.com/datalab-to/marker) taught us a lot. The paper in the pictures is by [Pini et al. 2023](https://doi.org/10.1007/s10055-023-00792-1), CC BY 4.0.

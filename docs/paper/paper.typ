// Build: typst compile --root . docs/paper/paper.typ
// Every measured number comes from evaluation/RESULTS.md; every example is real output. Pictures: docs/images/draw.py
#set document(title: "paper2ai: Making Academic Papers Readable for AI Assistants", date: datetime(year: 2026, month: 12, day: 26))
#set page(paper: "a4", margin: (x: 2.4cm, y: 2.3cm), numbering: "1")
#set text(font: "Libertinus Serif", size: 10.5pt, lang: "en")
#set par(justify: true, leading: 0.62em, spacing: 0.95em)
#set heading(numbering: "1.1")
#show heading.where(level: 1): set text(size: 13pt)
#show heading.where(level: 2): set text(size: 11pt)
#show heading: set block(above: 1.4em, below: 0.7em)
#show raw: set text(font: "DejaVu Sans Mono", size: 1em)
#show link: set text(fill: rgb("#1757ac"))
#set figure(gap: 0.8em)
#show figure: set block(above: 1.5em, below: 1.5em)
#show figure.caption: it => align(left, text(size: 9pt)[*#it.supplement #context it.counter.display(it.numbering).* #it.body])
#show figure.where(kind: table): set figure.caption(position: top)
#set table(stroke: none, inset: (x: 5pt, y: 3.6pt))
#show table: set text(size: 9pt)

#let ink = rgb("#191919")
#let soft = rgb("#5f6368")
#let rule = 0.5pt + ink
#let thin = 0.3pt + soft
#let code(body, size: 6.4pt) = block(width: 100%, fill: rgb("#f5f5f5"), inset: 7pt, radius: 2pt, align(left, {
  set text(size: size); set par(leading: 0.5em, justify: false); body }))
#let part(label) = align(left, text(size: 9pt, weight: "bold", label))
#let head(..cells) = table.header(table.hline(stroke: rule), ..cells.pos().map(c => strong(c)), table.hline(stroke: rule))

#align(center)[
  #text(size: 17pt, weight: "bold")[paper2ai: Making Academic Papers Readable\ for AI Assistants]
  #v(0.2em)
  The paper2ai authors \
  #text(fill: soft)[Draft, 26 December 2026]
]

#v(0.6em)
#block(inset: (x: 1.2em))[
  *Abstract.* Researchers now analyse, review and write papers together with AI assistants, but the papers reach the assistant as PDFs, a format made for printing. We ask what a paper must offer so that an
  AI can work with it, and present paper2ai, an open-source program that turns a PDF into such a file: copied text, tables compared with the words stored in the PDF, the values of charts, printed page numbers, and
  a first file that tells the assistant how to use a whole library. In a library of 107 papers, assistants answered 165 questions from our files without a measurable difference to the PDFs, in half the time and at about the same price for each question, the conversion (\$0.40 a paper) not counted. Checking paragraphs with five cited claims took them 38 to 44% fewer
  tokens. The files of two free converters, which hold no usable figures, failed on most questions about figures; for plain text one of them did as well. Of 349 tables in 119 papers opened only after the program was frozen, an AI judge found 94.3% right in a first test and 99.4% in a second, after repairs; MinerU 4.4.6 reached
  86.4% and 78.6%, Marker 2.2.1 51.1% and 50.3%. The same model does as well or better when it reads one table at a time from the PDF, and a strict count without a judge shows no certain lead over MinerU. When a file marked a value as uncertain, assistants told the user in 73 of 80 cases. The gain of a conversion is therefore not a better answer, but less reading for each one.
]

= Introduction

A doctoral student compares the effect sizes of forty studies. A reviewer checks whether an abstract agrees with the tables behind it. An author makes sure that each cited paper says what the draft claims. All three increasingly hand this work to an AI assistant, and all three hand it PDFs.

A PDF describes a printed page. It records where each letter stands, not which letters form a column, a table or a sentence, and it keeps the values of a chart only as a picture. An assistant can cope in two ways, and both have a price. It can extract the stored text: that is quick, but columns run into
each other, tables fall apart, figures vanish, and text that nobody sees on the page comes along (@draft). Or it can look at pictures of the pages: that shows everything, but has to be repeated for every question and every paper.
Converting each paper once into a form made for the assistant avoids both, if the conversion can be trusted. This is the weak point. In our tests on new papers, MinerU wrote 14 and 21% of the tables wrong and Marker 49 and 50%, and their files gave no sign of it.

#figure(placement: auto,
  image("../images/hero-light.svg", width: 100%),
  caption: [The purpose of a conversion: two printed pages, the lines an assistant gets for them ("\~" marks values estimated from the axis), and an answer it gave from the file, with the pages to cite. Pages 2124 and 2125 of Pini et al. @pini, CC BY 4.0, cropped.],
) <purpose>

This paper asks what a paper must offer to be readable for an AI, builds it, and measures whether it helps (@purpose). The questions are:

- *RQ1.* What changes for an assistant that analyses papers or checks a written text when it gets converted files instead of PDFs?
- *RQ2.* How many tables of unseen papers come out right, compared with other converters and with the model alone?
- *RQ3.* Which reading errors does a comparison with the PDF's own words reveal, how often does it doubt a table that is right, and does the assistant pass a doubt on?
- *RQ4.* What is left when the PDF holds no words, as in a scan?

We contribute (1) seven requirements for a paper that an AI is to read, with the evidence for each and its strength (@sec-needs); (2) paper2ai, an open-source program that meets them (@sec-system); (3) measurements with a library of 107 papers and with 119 papers opened only after the program was frozen, including the results that speak against converting (@sec-eval);
and (4) advice on when a conversion helps a researcher and when it does not (@sec-use).

#figure(placement: auto,
  {
    part[What the page shows]
    image("figures/draft.png", width: 80%)
    part[What a common extraction tool returns (`pdftotext -layout`, first lines, indentation shortened)]
    code(raw(read("figures/draft.txt"), block: true), size: 5.7pt)
    part[What paper2ai writes]
    code(size: 6.8pt)[With limited space on product labels, brands are turning to augmented reality packaging. Customers can scan a QR code on a product label to access additional
      information about the item [146]. Figure 4 shows a scheme of an example use of augmented reality in a store. …]
  },
  caption: [An invisible draft inside a published PDF. An assistant that extracts the text gets both versions mixed. Page 22 of Wolniak et al. @wolniak, CC BY 4.0, cropped.],
) <draft>

= Related work

*Converting papers.* Docling @docling and MinerU @mineru combine a layout model with the text stored in the PDF. Nougat @nougat, olmOCR @olmocr and its successor @olmocr2 let a model transcribe the page; olmOCR 2 was trained with automatic tests as reward. Current systems of this kind are small: MinerU 2.5 Pro has 1.2 billion parameters @mineru25pro and PaddleOCR-VL
0.9 billion @paddleocrvl. Marker @markerrepo rebuilds tables from the stored text and asks a model when it is unsure. These programs are judged by how much their output resembles the page, for example on OmniDocBench @omnidocbench or olmOCR-bench @olmocr. Whether an assistant can work with the output is a different question.

*Reading converted papers.* The evidence is mixed. CLEAR @clear converts papers to Markdown with described figures; on 19 questions about figures, written from the converted files, these beat the PDF in four of six model pairs at a fraction of the cost. In OfficeQA Pro @officeqa, three assistants found more answers in documents parsed by the authors' own product than in PDFs without a text layer. A study of long documents @longdocqa found page pictures
at least as good as extracted text, except for tables. None of these looks at a researcher's library or at checking a written text. Benchmarks for the claims of papers show how much depends on tables and figures: models stay far behind experts in SciVer @sciver, and on figures in SciClaimEval @sciclaimeval.

*Errors that nobody sees.* Vision-language models tend to rewrite what they cannot read into something plausible @readrewrite. In systematic reviews, numbers are the weak point: across 27 studies, language models extracted numerical data with 47 to 88% accuracy @shankar, and people make mistakes too, 11.0% of the data elements in one study within real reviews @gartlehner. A parser's own confidence does not
solve this, as calibrated scores can still miss most wrong words @carp. Other ways are agreement between several models @prismalign @consensus, a second reading of suspicious parts @parsefixer, and another model as judge, whose scores proved unstable as feedback @kim.

*Checking against the PDF's own words.* The idea we use for tables is not new. The closest work is quotable @quotable, a tool released two months before ours: a model reads a table, fixed code looks up every value and its position in the PDF's text, and flagged cells are read once more. PDF-Detox @pdfdetox takes the numbers of a table from that text and flags what it cannot verify; by its own count, 7.1% of the numbers in a benchmark stayed wrong without a flag. pagemark @pagemark
compares page by page, and OCRia-1 @ocria uses such a comparison to clean training data. We build the check into a complete paper for an assistant, plant errors to see which it catches, and ask whether an assistant passes its doubts on.

= What makes a paper readable for an AI <sec-needs>

People skim a paper; an assistant lists files, searches for a word, opens a few lines and pays for every token it reads. We recorded each command that assistants gave in our experiments, and an AI agent read finished files in their place. From this come seven requirements (@needs). The first three concern content, the others the way it is laid out. Not all rest on equally firm ground, so the table says of each whether it was measured, seen in a trial, or is our judgement. No requirement was tested by removing it alone.

#figure(placement: auto,
  table(columns: (auto, 1.05fr, 1.5fr), align: left, inset: (x: 5pt, y: 4.5pt),
    head[Requirement][In paper2ai][Evidence],
    [1. Complete], [Everything visible is in the file. What is left out, such as hidden text and page headers, is listed], [_Measured._ 213,912 printed lines of 227 papers looked up by another program: 191 not found, none of them a visible sentence of the text. The search notices 90% of single deleted sentences],
    [2. Figures in words], [Values of charts, labels, arrows, a short description], [_Measured, mixed._ On 20 questions about figures Claude Haiku, a small model, was right 20 times in one run and 15 in another, against 13 with the PDFs; Claude Sonnet, a stronger one, 20 and 20. When the pictures lay beside the file, descriptions brought no gain],
    [3. Honest], [Verified and doubtful tables are named; "\~" for estimates; [?] where a scan is hard to read], [_Judgement:_ a wrong value that looks right does the greatest harm. _Measured:_ assistants pass such a mark on in 73 of 80 cases],
    [4. Findable], [One sentence for each line; merged cells repeated in each row; contents with line numbers], [_Trial_ with 11 questions, one sentence for each line and all papers side by side: 6.5 instead of 7.0 steps, tokens unchanged. Contents list: 7% (Sonnet) and 15% (Haiku) fewer tokens],
    [5. Citable], [The printed page number stands before the text of each page], [_Measured,_ see @writing. PDF page 5 may be page 2121 of the journal],
    [6. Compact], [Plain Markdown], [_Measured._ For tables with merged cells, HTML took 28% more characters. Whole papers took 8% more tokens as JSON and 13% more as HTML, without better answers],
    [7. Self-explaining], [A first file, `00-START-HERE.md`, lists all papers and says how to search, cite and trust them], [_Measured_ with Haiku: 16% fewer tokens (1 to 28%) than with our earlier list, `papers.md`, which stood last in the folder and was opened for only 22 of 165 questions],
    table.hline(stroke: rule)),
  caption: [Seven requirements for a paper that an AI is to read. The sources are described in @sec-eval[Section].],
) <needs>

Compactness needs a remark, since fewer tokens are often the reason to convert. In the 107 converted papers, running text makes up 58% of the characters, references 18%, figures 15%, tables 6% and the head of the file 3%. Read as a whole, such a file is _larger_ than the PDF: four papers took 28,000 to 70,000 tokens each, against 19,000 to 41,000 as page pictures.
The saving comes from not reading the whole, which is what requirements 4 and 7 are for. An assistant that can open files but not search them saves nothing: with four papers, Sonnet then needed 40 to 47% more tokens with our files than with the PDFs.

= The system <sec-system>

paper2ai runs on the user's computer (@pipeline). For whatever has to be read from a picture it calls a vision-language model the user already has: a command-line app they are signed in to, or a server of their own, also on the same computer. The program has about 6,000 lines of Python, needs no graphics card, and is released under the MIT licence.

#figure(placement: auto,
  image("../images/pipeline-light.svg", width: 100%),
  caption: [How a paper is converted. Only tables can be called _verified_. Formulas and printed values in figures are compared more loosely, and scans have nothing to be compared with.],
) <pipeline>

Four words are used in one sense throughout. The _stored words_ are the words with their positions that the PDF holds; they can differ from what is printed. The _reader_ is the model that reads pictures during the conversion. The _assistant_ is the AI that later works with the files. The _check_ is the comparison of a table with the stored words.

== Text is copied

PDFium @pdfium supplies each letter with its position. The layout model PP-DocLayoutV4 @layout finds columns, tables, figures, captions, headers and footers on the picture of the page, and their reading order. Running text
is assembled from the stored letters and never retyped by a model. Three repairs concern what a PDF stores badly. Letters of symbol fonts are translated or read by the model, because the stored letter is often
another one ("lg" for "μg"). Raised and lowered letters are marked, so that 10#super[5] does not become 105. Text that cannot be seen on the page is left out and reported, since it can be a leftover (@draft) or an instruction meant for an AI.

== Tables are read, then checked <sec-check>

The reader receives the picture of the table and the stored words of that region, and returns the cells with their spans. It is told to take the spelling from the words and the arrangement from the picture. Reading and stored words are therefore
not independent in spelling, but the check that follows uses no model. A table is _verified_ when four conditions hold:

+ *Complete.* Every printed word of the region belongs to exactly one cell.
+ *Nothing added.* No cell holds a letter, digit or sign that is not printed there. A minus sign, a star and a decimal point count as much as a digit. Spacing, bold print and the kind of dash inside a word do not count.
+ *In its place.* The words of a cell stand where the other cells of its row and column stand, and in the same order as on the page.
+ *Not merged.* No cell holds two printed rows or columns, judged by the distances between the words and by the lines drawn on the page.

Whatever violates a condition is sent back to the model once, with the place and the reason (@check). The program separates a _fault_, which the printed words prove, from a _hint_, which only looks odd,
such as a possible second row in a cell. After the second look a hint is settled by the model, and the file notes it. A fault that remains makes the table _doubtful_: the file names each cell, and if more than a tenth of the words are in dispute it adds
the printed text. If reader and PDF still disagree on a letter, digit or sign, the cell shows the reader's version and the note below the table the stored one, because a PDF can store wrong letters too.

#figure(placement: auto,
  image("../images/check-light.svg", width: 100%),
  caption: [How a wrong digit is found. The boxes are the words and places stored in the PDF; the message is the program's own (its hints about the merged cells are left out). We changed the digit for this example. Table 3 of Pini et al. @pini, CC BY 4.0, cropped.],
) <check>

== Figures, formulas and scans are read and marked

The model returns the values of a chart as a table, with "\~" before every value it estimated from an axis, together with the printed labels, the arrows of a diagram and a short description. It is given the abstract and the sentences that mention
the figure, but may report only what it sees. In a displayed formula, letters, digits and signs are compared with the stored text, not their arrangement. A scanned page is transcribed as a whole. There the model is asked to write [?] after every number, name or word it is not sure of, and
a page with such a mark is announced as hard to read.

== One file for each paper, one guide for the folder

A file opens with the state of its tables and a list of contents with line numbers. Quote blocks mark what a model wrote. Marks such as `<!-- page 9, printed 2125 -->` stand before the text of each page. For several papers the program writes `00-START-HERE.md`, whose name sorts before all papers, because assistants begin by listing a folder and often look at the first
hundred names only. It says in five points how to find, cite and trust a passage, gives each paper one line with title, authors and place of publication, and then the abstracts. All of this is copied from the papers and declared to be data, since a paper could contain instructions meant for an AI.

= Evaluation <sec-eval>

== Set-up

*Models.* Tables were read by Claude Sonnet 5.6 and Claude Haiku 5.5, both at low effort. All runs took place between 23 and 26 December 2026 on one Apple laptop, one run for each condition unless stated. @versions says which version of the program each test used.

*Other converters.* We compare with MinerU 4.4.6 (`standard`), Marker 2.2.1 (`fast`, its default on this computer) and MarkItDown 0.1.10. MinerU's `advanced` and Marker's larger modes need other hardware and were not run. MinerU was tested on tables only, not in the library. Marker found no pictures on this computer, also when asked for them. Version 4.5 of MinerU appeared after our tests on new papers; we ran 4.5.4 on the public benchmark and on the second set of new papers. The models inside MinerU and Marker are small and run on the user's computer for free, whereas our tables were read by a much larger model over the internet. This is a comparison of programs as people get them, not of models of equal size. A further condition uses no converter: Sonnet receives the PDF and is asked for one table at a time.

*Data.* @data lists the material. The program had been developed on 240 other pages of the benchmark, and its model chosen on 40 more. Before each test on unseen papers the program was frozen and a plan with the main comparisons written down; the plans were not registered with a third party. The repository holds them with their dated changes, and the scripts.

#figure(placement: auto,
  table(columns: (auto, 1fr, 1fr), align: left,
    head[Material][What it is][Who knows the right answer],
    [Planted errors], [9,129 errors of 25 kinds, planted in 399 tables of the library below that the check had accepted], [the script that planted them],
    [New papers, two tests], [176 tables of 59 and 173 tables of 60 arXiv papers from 15 fields, drawn by rule], [the authors' LaTeX and the printed page],
    [olmOCR-bench @olmocr], [118 pages with 484 tests on tables, columns, headers and footers], [the makers of the benchmark],
    [Library], [107 papers and theses on human-computer interaction, 2,683 pages; 165 questions and 4 comparison tables], [an evidence list with quotes made earlier; for tables and figures, a model that saw only the pages],
    [Paragraphs], [16 paragraphs of 5 sentences, each citing another paper of the library; 33 of 80 sentences made false in one point], [the same list, facts not used before],
    [Marked values], [40 papers of the two tests on new papers, one value in each marked as uncertain], [no answer needed: does the reply mention the doubt?],
    [Scans], [32 fresh pages printed badly on purpose, 32 printed well; a real scan of 14 pages; 90 real scanned pages of olmOCR-bench], [the text of the originals; the makers of the benchmark],
    table.hline(stroke: rule)),
  caption: [Material of the evaluation.],
) <data>

#figure(placement: auto,
  table(columns: (1.3fr, 1.1fr, 1fr), align: left,
    head[Test][Version of the program][Pages known to the makers?],
    [Benchmark, 118 pages (@bench)], [23 December], [no],
    [Library, 165 questions (@library)], [23 December, layout tuned in a pilot with other questions], [the papers yes, the questions no],
    [New papers, first test (@tables)], [24 December, morning], [no],
    [New papers, second test (@tables)], [24 December, after repairs], [no],
    [Paragraphs (@writing); planted errors (@planted); scans; marked values], [26 December], [the papers yes; paragraphs, scan pages and questions no],
    table.hline(stroke: rule)),
  caption: [Which version was tested on what.],
) <versions>

*Judging the new papers.* A table counts as right when nothing in it would mislead a reader. Claude Opus 5.6 compared each version with the page and the LaTeX without knowing which program had made it. Every table it called wrong (of MarkItDown's 20) and 10 of each program that it called right were then examined by further
AI agents, also without names, and their verdict counted. This changed little: in the first test 166 right tables of paper2ai stayed 166, MinerU's 151 became 152, Marker's 91 became 90. No person judged a table; wherever this paper says "we looked at", AI agents did so and reported. As a control, the judge found 20 of 20 planted digits in each test and gave 19 of 20 copies the verdict of the original; merged rows were not planted. Because judge and reader come from the same company, we add a
_strict count_ without any model: a table passes if all numbers of each LaTeX row stand in one row, in order, with nothing else between them. It also fails right tables that are written differently.

*Corrections after the scores were known.* Two faults of the scoring script were found late: it removed stars from what the judge saw, and it had dropped one printed table. We corrected them for all programs and judged the cases concerned again. With the scripts as frozen, paper2ai had 165 of 176 and 169 of 172 tables right, the PDF 173 and 169, MinerU 151 and 134, Marker 90 and 87. This paper prints the corrected scores; the
order is the same. Before any verdict, 5 of 181 tables of the first test were dropped for all programs because their LaTeX holds no values.

*Statistics.* Intervals are 95% intervals from drawing whole papers, pages or paragraphs again 10,000 times, because tables of one paper are not independent. Tokens are all tokens sent to the assistant in all its steps, repeated ones included; repeated ones are cheaper, which is why tokens and price differ. Paired differences are also tested with the exact McNemar test; with several comparisons the p values are corrected by Holm's method. Bold numbers in tables are the best of their group.

== RQ1: What does a converted library change? <sec-library>

We put 107 papers into one folder and let Claude Code answer 165 questions, each in a new session and without a hint where to look. The folder held either the PDFs, our files, or those of Marker or MarkItDown. With PDFs the assistant could look at the pages and also extract their text. Half of the 80 claims to be verified had been
falsified by changing one value, direction or name.

#figure(placement: auto,
  table(columns: (1fr, auto, auto, auto, auto, auto, auto, auto), align: (left, right, right, right, right, right, right, right),
    head[][Claims (80)][Sentences (45)][Tables (20)][Figures (20)][All (165)][Tokens][Seconds],
    [*Sonnet 5.6*], [], [], [], [], [], [], [],
    [paper2ai], [80], [45], [20], [20], [*165*], [69,851], [*8.9*],
    [PDFs], [80], [45], [20], [20], [*165*], [79,558], [17.3],
    [MarkItDown], [79], [45], [18], [7], [149], [78,187], [10.7],
    [Marker], [77], [43], [19], [5], [144], [81,379], [10.4],
    table.hline(stroke: thin),
    [*Haiku 5.5*], [], [], [], [], [], [], [],
    [paper2ai], [76], [45], [18], [20], [*159*], [96,622], [*9.8*],
    [PDFs], [78], [45], [20], [13], [156], [112,650], [20.1],
    [MarkItDown], [76], [45], [16], [5], [142], [110,326], [14.7],
    [Marker], [72], [43], [19], [4], [138], [112,224], [12.5],
    table.hline(stroke: rule)),
  caption: [Right answers about a library of 107 papers, and mean tokens and seconds for a question. Marker failed on 3 of the 107 papers, which concerns 6 questions, and found no pictures in its default mode on this computer.],
) <library>

*Against the PDFs we found no difference in right answers* (@library; p = 1 and p = 0.58). The strong model is at the ceiling, so the questions could not show a small one. What changes is the effort. With our files, a question took about half the time (0.51 and 0.49 times) and 12 to 14% fewer tokens, but not less money: 1.04 times the price of the PDFs (0.99 to 1.09) with Sonnet and 1.05 times (0.98 to 1.13) with Haiku. Most of the gain in time comes from having text at all, since the other converters' files were nearly as quick with Sonnet.

*Against the other converters the difference lies in figures.* Of 20 questions about figures, Haiku answered 20 from our files, 13 from the PDFs, 5 from MarkItDown's files and 4 from Marker's. The whole lead rests on these questions, whose answers were read from the pages by a Claude model; without them no two conditions differ significantly. Describing figures in advance is not always worth its price. In a second run,
in which the assistant could open the pictures beside the file, it was right 19 times of 20 with descriptions and 20 times without them (Sonnet), and 15 and 16 times (Haiku). That Haiku had 20 in the first run and 15 in the second shows how much single runs vary. Reading figures had taken 55% of all money we spent on readers; it can be switched off.

*Plain sentences need no special file.* All 45 were found with MarkItDown's files too, and 43 with Marker's. For work that needs only the text, a free converter is enough. Without the questions about figures, Haiku was even slightly behind the PDFs with our files (139 against 143 of 145).

*Pages.* For 87 questions and claims the evidence list names a printed page. Sonnet gave it in 78 cases with our files and in 83 with the PDFs, Haiku in 66 and 63. This was before the repair described below.

*Checking a written paragraph takes 38 to 44% fewer tokens.* Somebody who writes hands over a paragraph and wants to know whether each sentence is true to the paper it cites. We gave the assistant 16 such paragraphs (@writing). We found no difference in verdicts between our files and the PDFs (80 and 79 of 80 with Sonnet, 77 and 76 with Haiku); 80 sentences would show only a difference of about ten points. MarkItDown's plain files did as well (78), since all claims stand in running text.
With our files the assistant needed 0.56 times the tokens (0.48 to 0.65) with Sonnet and 0.62 times (0.51 to 0.75) with Haiku, 0.50 and 0.63 times the time, and 0.75 and 0.79 times the money, the conversion not counted. The saving is larger than for single questions, because five papers have to be opened in one conversation and everything read stays in it.

#figure(placement: auto,
  table(columns: (1fr, auto, auto, auto, auto, auto), align: (left, right, right, right, right, right),
    head[][Right verdicts (80)][Right page (54)][Tokens][Seconds][US dollars],
    [*Sonnet 5.6*], [], [], [], [], [],
    [paper2ai], [*80*], [47], [*152,027*], [*24.0*], [*0.183*],
    [PDFs], [79], [*52*], [272,142], [48.4], [0.243],
    table.hline(stroke: thin),
    [*Haiku 5.5*], [], [], [], [], [],
    [paper2ai], [77], [43], [*415,030*], [*44.3*], [*0.017*],
    [paper2ai with the earlier list], [75], [44], [493,773], [48.9], [0.018],
    [PDFs], [76], [44], [671,442], [70.0], [0.021],
    [MarkItDown], [*78*], [38], [585,388], [75.5], [0.021],
    [Marker], [71], [23], [448,259], [51.9], [0.018],
    table.hline(stroke: rule)),
  caption: [Checking 16 paragraphs with five cited claims each. "Right page": the number given is one that the evidence list names for the fact, for the 54 sentences whose page is known. Tokens, time and price are means for a paragraph.],
) <writing>

*Page numbers were our weak point.* With Sonnet the PDFs led in pages to cite, 52 against 47 of 54. Six of our seven misses had one cause: the printed numbers of three journals were of a kind our program did not recognise, such as 112827 or 15:8 for page 8 of article 15. The assistant had cited what our file told it. After a repair, the same paragraphs gave 54 of 54 right pages with Sonnet and 53 with Haiku, at the same cost and with 80 and 78 right verdicts. Smaller repairs made after that were not tested in this way. Since these questions had shown us the fault, other papers may do less well.

== RQ2: Are the tables of unseen papers right?

@tables shows the main result. In both tests, more tables were right with paper2ai than with the three converters. The lead over MinerU was 8.0 points in the first test (3.0 to 13.2) and 20.8 in the second (14.3 to 28.2), that over Marker 43.2 and 49.1 points. In the second test, 36 tables
were right only with paper2ai and none only with MinerU. The newer MinerU 4.5.4 gave the same output for 150 of the 173 tables; with a new judgement of the other 23 it reaches 134 right tables (77.5%), so the picture does not change.

#figure(placement: auto,
  image("../images/tables-light.svg", width: 100%),
  caption: [Right tables of papers opened only after the program was frozen, and "silent errors": wrong tables that the file does not mark. For the PDF, the model's answer is the output. Between the tests, paper2ai was repaired; the other programs were the same in both.],
) <tables>

*The reader alone is as good.* Given the PDF and asked for one table at a time, Sonnet got 173 of 176 and 172 of 173 tables right, against 166 and 172 with paper2ai. The difference in the first test is not significant (p = 0.46), but it had an instructive cause: in five of our wrong tables the model had read
everything correctly, and our program had then replaced its reading with the PDF's poorer text (@sec-lessons). So the check cost right tables there. Whether it also repaired others was not measured, since the tables were not scored with the check switched off. What it surely adds is a statement about each table. Reading one table from the PDF costs about \$0.10 and 8.7 seconds each time it is needed; converting a whole paper costs about \$0.40, once.

*The strict count is less clear.* By it, paper2ai passed 64.2% and 65.3% of the tables, MinerU 65.3% and 60.1%, Marker 55.7% and 55.5%, and the plain PDF 67.6% and 72.3%. Here paper2ai has no significant lead over MinerU, and the PDF is ahead of paper2ai, in the second test
significantly (p = 0.02). In that test we looked at all 17 tables that another program passed and paper2ai failed: only ways of writing differed, no value.

*A public benchmark marks more strictly.* On 118 pages of olmOCR-bench that we opened only after freezing the program, paper2ai passed 89.4% of the 246 table tests (@bench). The share is lower than on the new papers because a test asks for exact wording: one expects "students" where page and file say "1,590 students". Two judges from different companies compared the 23 failed tests (counted without regard to spaces, punctuation and capitals, which we call _by content_) with the page: 11 were right in our file, 5 were wrong, and 7 depend on how strictly one reads the test. The failures of the other programs did not get this second look. Counted by content, the lead over MinerU 4.5.4 is 6.5 points and not certain (−1.1 to 14.6). The lead is 8.5 points over MinerU 4.5.4 (0.5 to 17.1) and 9.8 over 4.4.6 (2.2 to 18.5). For headers and footers the order is reversed: paper2ai keeps the journal's name, volume
and pages on a title page, because they are needed for citing, and it also keeps some clutter.

#figure(placement: auto,
  table(columns: (1fr, auto, auto, auto), align: (left, right, right, right),
    head[Tests passed][Tables (246)][Reading order (150)][Headers and footers left out (88)],
    [paper2ai, Sonnet 5.6], [*89.4%*], [88.0%], [80.7%],
    [paper2ai, Haiku 5.5], [89.0%], [*90.0%*], [80.7%],
    [MinerU 4.5.4, `standard`], [80.9%], [86.0%], [95.5%],
    [MinerU 4.4.6, `standard`], [79.7%], [84.0%], [*97.7%*],
    [Marker 2.2.1, `fast`], [69.1%], [76.7%], [*97.7%*],
    table.hline(stroke: rule)),
  caption: [olmOCR-bench, 118 pages. The makers of Marker report 90.9% on tables for a larger mode that we did not run @markerrepo; other open models report 90 to 92% on the tables of the whole benchmark.],
) <bench>

*Without an account.* With the open model Qwen 3.5 running on the laptop, paper2ai passed 87.8% (9 billion parameters), 86.6% (4 billion) and 66.3% (2 billion) of the same table tests, against 92.3% for Sonnet with the same version of the program. These pages were known by then, so the figures show an order of magnitude. The larger two needed
close to a minute for a page with tables.

*Formulas.* arXiv publishes many papers as web pages made from the authors' LaTeX, which gives an answer key that no model wrote. Of 11,260 formulas inside sentences of 116 papers, 10,658 could be located in our files, and 98.45% of these had the authors' letters, order, and raised and lowered positions. The program was repaired
with the same papers, so new ones may do worse. In displayed formulas all signs were present in 98.1% with Sonnet as reader, 97.3% for MinerU and 96.8% with Haiku.

== RQ3: Which errors does the comparison find? <sec-errors>

We took 399 tables of the library that the comparison had accepted, planted up to two errors of each kind that a table allows, and ran the comparison again (@planted). It refused 74% of the wrong tables outright. For another 25% it asked the reader to look again, because the words allow two readings; there the reader decides, and the file keeps a note. In a trial with 40 planted errors sent back, Sonnet corrected 39 and Haiku 35.
In 80 of 9,129 cases (0.9%) nothing was noticed. In 311 tables of new papers it was 11 of 4,131 (0.3%).

#figure(placement: auto,
  table(columns: (1fr, auto, auto, auto, auto), align: (left, right, right, right, right),
    head[Planted error][Planted][Refused][Asked again][Missed],
    [A digit, sign, star or dash changed, added or lost inside a value], [2,107], [2,090], [9], [8 (0.4%)],
    [A value, a dash or a whole row lost, or words added], [2,536], [1,856], [667], [13 (0.5%)],
    [A value in the wrong row or column], [2,410], [2,288], [116], [6 (0.2%)],
    [Two rows or two columns written as one], [2,076], [492], [1,531], [53 (2.6%)],
    table.hline(stroke: thin),
    [All], [9,129], [6,726], [2,323], [80 (0.9%)],
    table.hline(stroke: rule)),
  caption: [Errors planted in accepted tables of the library. The rules had been written while looking at tables of the same library.],
) <planted>

Merged rows and columns are the hardest, since every value is still there. The program had learned to notice them only after an earlier version missed 20% of merged rows and 11% of merged columns.

*Right tables are doubted too.* In the finished files of the 107 papers, 11 of 445 tables with text (2.5%) are marked doubtful. An earlier version had doubted 28 of 281; compared with the page, all 28 were right. The cause is mostly a damaged font, for example one that stores
"€" as the letters A and C. A warning therefore means "look at this table", not "this table is wrong". On the new papers (@warn), 5 of 25 warnings stood at a wrong table (reader: Sonnet, both tests), and 5 of the 11 wrong tables had a warning. Of the tables without a warning, 153 of 158 and 165 of 166 were right.

#figure(placement: auto,
  table(columns: (1fr, auto, auto, auto, auto), align: (left, right, right, right, right),
    table.header(table.hline(stroke: rule), [], table.cell(colspan: 2, align: center)[*First test (176)*], table.cell(colspan: 2, align: center)[*Second test (173)*],
      [], [*Sonnet*], [*Haiku*], [*Sonnet*], [*Haiku*], table.hline(stroke: rule)),
    [Right, no warning], [153], [148], [165], [160],
    [Right, with a warning], [13], [17], [7], [9],
    [Wrong, with a warning], [5], [7], [0], [1],
    [Wrong, no warning], [5], [4], [1], [3],
    table.hline(stroke: rule)),
  caption: [What a warning of paper2ai is worth on tables of new papers. The program was repaired between the tests.],
) <warn>

*Assistants pass a doubt on.* A mark helps only if the assistant does not keep it to itself. We put a doubt on one value in each of 40 converted papers, exactly as the program writes it: on a table cell in 20 papers, and as [?] behind a number on a page announced as a scan in 20 others. Then we asked for that value without mentioning any doubt. Sonnet told the user in 39 of 40 answers
that the value was uncertain, Haiku in 34 of 40; another model judged the answers. A typical answer gave the value and added that the conversion had flagged the cell and that it should be looked up. In 20 control questions on files without a mark, one answer reported a doubt.

== RQ4: What is left without printed words? <sec-scans>

A scan holds no stored words to compare with. On clean scans hardly any were needed: in a real scan of 14 pages whose text we know, none of 7,406 words was wrong, and on 32 pages that we printed and scanned artificially at good and medium quality none of 2,728 numbers; in an earlier set 1 of 1,922. On the 90 real scanned pages of olmOCR-bench, 120 of 125 table tests, 112 of 137 on reading order and 73 of 100 on headers passed (84 before we decided to keep the journal's line on a first page).

Bad scans are another matter. At 90 dots per inch, 99 of 868 numbers were wrong (11%), and nearly all looked believable, such as 0.154 for 0.134. We tried to replace the missing words by a second reading. Another model marked 95 of the 99 wrong numbers but also 554 right ones; the same model, given half pages, marked 62 of the wrong numbers and 90 right ones. We therefore ask the
reader itself to mark what it is not sure of. On 32 fresh bad pages with about 1,800 numbers, wrong numbers without a mark fell from 50 to 10, counted by hand. The reader does not read better: a script that also counts other spellings found 93 wrong numbers before and 96 after, wrong names and words rose from 73 to 102 because it now dares a marked guess where it had left a gap, and about 390 right numbers were marked as well. Only 39 of the 102 wrong words carried a mark. The marks work best with Sonnet; Haiku and Gemini marked 29% and 44% of their wrong numbers.

== What we learned while building <sec-lessons>

*A checker can do more harm than good.* The first version let the PDF's text win whenever reader and PDF disagreed. In 212 tables it had changed 36 cells after the model's answer, and all 36 were worse than before. In the first test on new papers, five of our wrong tables came from the same rule: a minus sign or a bar over a letter that the page shows and the PDF
does not store. After the second test AI agents examined all 309 cells that the program had changed in 227 papers; one was better than the reader's own. Today the PDF's version is taken only where both say the same and differ in a gap, a dash or a raised position; a different word, digit or sign is reported and not replaced.

*Fewer rules found more.* We switched off 117 rules and conditions of the check one at a time, over 1,660 stored answers and 6,618 planted errors. Twelve could go and one was narrowed. Needless questions to the model fell from 192 to 114 and missed errors from 57 to 38. Six further rules had never been needed by a real table, but returned after a reviewer constructed errors that passed without
them, such as "12 345" read as "123 45".

*The second look seldom corrects.* Of 82 second answers by Sonnet, 80 were the same as the first. Haiku improved 10 of 85 and spoiled 2.  With a strong reader, then, the check mainly tells the user what was confirmed.

*Scores on known pages are too high.* On benchmark pages studied during development, 97.1% of the table tests passed by content; on the frozen test it was 90.7%.

= Use cases <sec-use>

@uses goes through the three kinds of work from the introduction, and adds cases in which another way is better. "Measured" means on material of this kind; the rest is marked as an example or as open.

#figure(placement: auto,
  table(columns: (auto, 1fr, auto), align: left, inset: (x: 5pt, y: 4.5pt),
    head[Task][What we found][Basis],
    table.cell(colspan: 3)[*Analyse many papers*],
    [Ask questions about a folder], [As many right answers as with PDFs, in half the time; clearly more than with the other converters where figures count], [measured, one library],
    [Fill a table that compares studies], [80 of 80 cells with Sonnet from files and from PDFs. With Haiku 79 against 75, for half the tokens; Marker's files gave 80], [measured on 4 tables],
    [Take values from tables], [Second test: 1 of 173 tables wrong without a warning; first test: 5 of 176], [measured, arXiv papers],
    [Take values from charts], [Marked as estimates; their accuracy on real charts was not measured], [open; not for a meta-analysis],
    table.hline(stroke: thin),
    table.cell(colspan: 3)[*Review a paper*],
    [Check a claim against its source], [80 of 80 claims judged correctly by Sonnet with files and with PDFs; 76 and 78 by Haiku], [measured; no difference shown],
    [Compare abstract and tables], [In a published preprint, Sonnet, asked to compare every number, found two that differ; the page confirms both], [example, one paper],
    table.hline(stroke: thin),
    table.cell(colspan: 3)[*Write with sources*],
    [Check a paragraph against its sources], [Verdicts as good as with PDFs (80 against 79 of 80 with Sonnet) for 38 to 44% fewer tokens and in 50 to 63% of the time], [measured, 16 paragraphs],
    [Give the page to cite], [54 and 53 of 54 after a repair that this test had led to; 47 and 43 before; 52 and 44 with the PDFs], [measured, 54 sentences],
    table.hline(stroke: thin),
    table.cell(colspan: 3)[*Better done otherwise*],
    [Look up one table in one paper], [The PDF and a strong model do as well or better], [measured],
    [Search the plain text of thousands of papers], [Sentences were found equally well in the files of free converters, and Marker is much faster], [measured],
    [Give a file to an assistant that cannot search it], [40 to 47% more tokens than with the PDFs], [measured, 4 papers],
    [Read a very bad scan], [Up to 11% of the numbers wrong; most of them are marked], [measured],
    table.hline(stroke: rule)),
  caption: [What the converted files are good for, and where another way is better.],
) <uses>

*Cost and speed.* In the second test a paper took 32 seconds on average with Sonnet, MinerU 4.4.6 37 seconds, and Marker about 5. The 107 papers of the library cost \$43.27 at list prices, or \$0.40 for a paper of 25 pages. Leaving out the figures halves this. In money alone the conversion hardly pays. With single questions it never does; at about \$0.06 saved for each checked paragraph (Sonnet), the library would be paid back after some 700 paragraphs, with Haiku after thousands. In time it is paid back after about 380 single questions, at 30 seconds for the conversion of a paper. What else it buys is pages to cite and a statement of what was checked. With a subscription, tokens count against an allowance instead.

= Limitations

- *One kind of test paper.* The 349 tables come from arXiv papers written in LaTeX. Papers of other publishers appear only in the benchmark and in the library, which covers one field and English texts.
- *Models judged models.* The judge of the tables, the reader, the assistants, most answer keys for figures and the author of the program's code are models of one company, and research has found models unstable as judges @kim. No person checked a verdict. The strict count and the public benchmark do not depend on them, and the former shows no certain lead over MinerU.
- *Other converters at their default.* Larger modes of MinerU and Marker may read tables as well as paper2ai does. MinerU, the strongest of them on tables, was not tested in the library or with the paragraphs.
- *Moving versions.* paper2ai was repaired after the first test on new papers and again after the second. The final version was tested only on known papers. The first file of a folder was changed after the library test and is measured only in the writing test. MinerU 4.5.4 was judged on new papers by the AI judge alone.
- *Verified means "like the PDF".* The comparison keeps the errors of the paper. It cannot decide whether a value printed once belongs to all rows beside it, and it does not see a small part of merged rows and columns.
- *Most warnings are false alarms.* On new papers, most tables with a warning were right, and half of the wrong ones had none (@warn).
- *Requirements were not tested one by one*, and the questions were too easy for the strong model to separate the better files.
- *Repeating the work.* The new papers can be drawn again by the rule. The library, its questions and the scans rest on copyrighted papers and are not published.
- *No people.* We measured AI assistants, not researchers. Whether people work faster or make fewer mistakes with the files is unknown, and we did not compare with PDFs uploaded to a chat window. For reviewing there is one example and no measurement of a whole review.
- *One computer.* macOS only; Linux and Windows are untested. Papers with handwriting were not tried.

= Future work

*A small open model that reads papers for AIs.* paper2ai uses large commercial models to read pictures. This costs about \$0.40 a paper, needs an account, and sends pictures of tables and figures to a company. The next step is a model of our own, made for one purpose: to turn a page of an academic paper into compact text that an
assistant can use, with fewer errors, few tokens, and on the researcher's own computer. We have not begun to train it; what follows is the plan and why we think it realistic.

- _Size._ Models with about one billion parameters read documents already @mineru25pro @paddleocrvl, and MinerU's passed 80.9% of the table tests in @bench. Inside paper2ai, the general model Qwen 3.5 with 4 billion parameters reached 86.6% without any training for the task, though on pages that were known by then. Its licence is Apache 2.0 @qwen35, so it can be a starting point.
- _Training data._ Authors' LaTeX sources on arXiv say what stands in each table and formula. A recent project built over 1.2 million annotated pages from openly licensed papers in this way @groundtex. We would use only papers whose licence allows it. Outputs of Claude or Gemini are not an option, because their terms forbid using them to train competing models @anthropiccommercial @geminiterms.
- _The check as a teacher._ olmOCR 2 learned from rewards given by automatic tests @olmocr2, and OCRia-1 used the PDF's text to clean its training data @ocria. Our comparison could give such a reward for any PDF with text, without a known answer. The risk is a model that learns to satisfy the check, so the errors it misses, and the 25% it only asks about, would need other tests.
- _Few tokens._ The output format would be a goal of the training and not a wrapping added later: compact codes for the structure of a table, such as OTSL, need about half the length of HTML codes @otsl. How short a table can become before an assistant misreads it has to be measured with questions, as in @sec-library[Section].
- _The bar._ On the tests of this paper, such a model has to match the large models in right tables and silent errors, at a fraction of their tokens and without an account. Otherwise it is not worth using.

*Studies with people.* The larger open question is whether researchers and reviewers make fewer mistakes or finish sooner. It needs a study in which they do their own work, some with PDFs and some with converted files. Uploads to chat windows, publishers other than arXiv, and languages other than English should be tested at the same time.

= Conclusions

We propose that a paper is readable for an AI when nothing is missing, figures are in words, passages can be found by a search and cited by page, and the file says what in it is uncertain and how to use it. paper2ai produces such files. Assistants worked with them about twice as fast as with PDFs, and we found no loss in right answers. Checking a written paragraph against its sources took 38 to 44% fewer tokens.

A conversion does not make a strong assistant smarter. Given the PDF and more time, it answered as well and read tables as well. Nor is every conversion a help. Questions about figures failed with the files of MarkItDown and Marker, and on new papers MinerU and Marker wrote 14 to 50% of the tables wrong without a sign of it. Whoever lets an AI analyse, review or write from converted papers should ask of the converter what they would ask of a research assistant: to say what they are not sure of. When our files did, the assistants passed it on.

#heading(numbering: none, level: 1)[Availability]
Program, evaluation scripts, plans with their dated changes, and all results including the unfavourable ones are in the project's repository (#link("https://github.com/Mseymur/paper2ai")[github.com/Mseymur/paper2ai]). The test papers and the library are copyrighted and not included; the arXiv papers are named by a rule that draws them again.

#heading(numbering: none, level: 1)[Use of AI in this work]
Claude, an AI model by Anthropic, wrote the program, the evaluation scripts and this text under the direction of the author. Models of the same family read tables, answered questions and judged results. The text was written in the steps of PaperOrchestra @paperorchestra: outline, figures, verified literature, sections, and rounds of simulated review. We did not adopt its instruction
to leave limitations unstated. The planted errors, the count without a model and the benchmark scores do not rest on a model's judgement.

#heading(numbering: none, level: 1)[Material from other papers]
The images in @purpose, @draft and @check come from articles under the licence #link("https://creativecommons.org/licenses/by/4.0/")[CC BY 4.0] and were cropped; boxes and corrections in @check were added.

#bibliography("references.yml", style: "ieee", title: "References")

// Build: typst compile --root . docs/paper/paper.typ
// The light version. Every measured number comes from evaluation/RESULTS.md; every example is real output. Pictures: docs/images/draw.py
#set document(title: "paper2ai: Making Academic Papers Readable for AI Assistants (light version)", date: datetime(year: 2026, month: 12, day: 30))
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
  #v(0.1em)
  #text(size: 12pt)[Light version: fewer tokens in, more right answers out]
  #v(0.2em)
  The paper2ai authors \
  #text(fill: soft)[30 December 2026 · program version 0.2.0]
]

#v(0.4em)
#block(width: 100%, stroke: thin, inset: 9pt, radius: 2pt)[
  *This is the light version.* It is a short, early report on what paper2ai does, how we tested it, and what came out. A longer research paper with a larger study is in preparation. We publish this one now so that others can use the program, repeat the tests and object.
]

#block(inset: (x: 1.2em))[
  *Abstract.* Researchers hand papers to AI assistants as PDFs, a format made for printing. paper2ai converts a paper once into a Markdown file made for an assistant: text copied from the PDF, tables compared with the words the PDF stores, figures written out as values, labels and relations, and the printed page number before each page.
  We describe the methods with which it raises what an assistant gets right and lowers what a question takes, and test the current version on 20 papers against MinerU, Marker and MarkItDown. We keep three measures apart: converting, correctness of the file, and asking. In the files, 98.8% of 331 facts of figures were right with paper2ai and 23 to 45% with the others; clean tables were right with all. With one file and nothing else, Claude Sonnet answered 94.0% of 117 questions right from our files and 47 to 64% from the others, Claude Opus 98.3% and 46 to 65%.
  100 right answers cost \$4.73 with our files and \$7.74 or more with the others. An assistant that may open the pictures of the figures makes up for a poor file, but reads more tokens. Converting costs \$0.28 to \$0.80 a paper; the others are free. The tests are small, and models of one company converted, answered and judged.
]

= The problem

An assistant can use a PDF in two ways. It can extract the stored text: then columns mix, tables fall apart and figures vanish. Or it can look at pictures of the pages: then it sees everything, but does so again for every question. A converter does the work once. Free converters such as MinerU @mineru and Marker @markerrepo now carry over running text and clean tables well. What gets lost are the figures: a file may hold the caption and a link to a picture, but not what the picture shows. A user who uploads that one file to an assistant cannot ask about it any more.

paper2ai is an open-source program for researchers who analyse, review and write papers with an assistant. This report answers three practical questions:

+ With which methods does paper2ai get more out of a paper while an assistant reads fewer tokens? (@sec-methods[Section])
+ Is what stands in the file right? (@sec-correct[Section])
+ Does an assistant answer better from it, and what does a question take? (@sec-asking[Section])

= Three measures <sec-measures>

Numbers about converters are easily mixed. We use three measures and name one with every number.

#figure(placement: auto,
  table(columns: (auto, 1fr, auto), align: left, inset: (x: 5pt, y: 4.5pt),
    head[Measure][Question][When],
    [*Converting*], [What does it take to make the file: price, tokens, time?], [once for each paper],
    [*Correctness of the file*], [Do its text, tables and figures say the same as the printed page? No question is asked.], [a property of the file],
    [*Asking*], [An assistant answers a question about the finished file. Is the answer right, and what does it take?], [every time somebody works],
    table.hline(stroke: rule)),
  caption: [The three measures. A right answer does not prove a right file: an assistant may open a picture or see through a mistake.],
) <measures>

*Why dollars.* Tokens of different models cannot be added up: at list prices, a token of Claude Haiku costs about a twentieth of one of Claude Sonnet, and a token that is read again about a tenth of a new one. We therefore also give what the same work costs at the list prices of the API. Users with a subscription pay nothing extra; for them the number shows how much of their allowance is used.

= Methods <sec-methods>

@pipeline shows the conversion. A vision-language model that the user already has, such as Claude through its own app, reads what exists only as a picture. Everything else is done by fixed code on the user's computer.

#figure(placement: auto,
  image("../images/pipeline-light.svg", width: 100%),
  caption: [How a paper is converted.],
) <pipeline>

== Getting more out of the paper

*Copy what can be copied.* Running text is assembled from the letters stored in the PDF and never retyped by a model, so it cannot be reworded. A layout model @layout finds columns, tables, figures and captions. Text that nobody can see on the page is left out and reported.

*Read tables, then check them without a model.* The model gets the picture of a table and the stored words of that region and returns the cells. Fixed code then compares every cell with the words and positions in the PDF. What does not agree is read once more; what still does not agree is marked as doubtful in the file (@check). The idea of checking against the stored words is not ours alone; quotable @quotable does it for single tables. In an earlier test we planted 9,129 errors in 399 tables; 80 (0.9%) got past the check.

*Write figures out.* The model is asked to go through every panel and series one by one and to return the data as a table, the labels, the relations in a diagram, and what it could not read. A value read off an axis carries a "\~". The figure is cut out whole, with all its parts, and comes with the abstract and the sentences that mention it. There is no text in the PDF to check these values against, so the strong model reads them.

*Say what is uncertain and where it stands.* Verified and doubtful tables, estimated values and unreadable places are marked. The page number printed in the journal stands before the text of each page, so that an answer can be cited.

#figure(placement: auto,
  image("../images/check-light.svg", width: 100%),
  caption: [The check of a table. The wrong digit was planted for this picture. Table 3 of Pini et al. @pini, CC BY 4.0, cropped.],
) <check>

== Making the assistant read less

An assistant works in steps: it lists files, searches, reads some lines, answers. In our recordings each step sent the whole conversation again, about 17,000 tokens even at the start. This shaped everything below: *fewer steps save tokens, shorter files hardly do.* Our files are in fact longer than those of the others, because the figures are written out. @methods lists what we do about it.

#figure(placement: auto,
  table(columns: (1.15fr, 1.5fr), align: left, inset: (x: 5pt, y: 4.5pt),
    head[Method][What it changed, where we measured it],
    [Put the content of a figure into the text, so that no picture has to be opened], [For 82 questions about figures, Sonnet had opened pictures for 36 with our files and for 79 with MinerU's (folder of papers, pictures at hand)],
    [One line for each sentence and each table row; a table of contents with line numbers], [The contents list alone: 7% (Sonnet) and 15% (Haiku) fewer tokens, in an earlier test],
    [Tell the assistant how to use the file, in the file. Never send it to a picture without need], [Our own note "check image before quoting" had sent it there. Without it and with a new note on estimated values, pictures opened at nine first questions fell from 5 to 0],
    [A guide in every folder (`CLAUDE.md`, `AGENTS.md`), which assistants read by themselves], [Research tasks with six papers, Sonnet: about 25% fewer tokens and 17% lower price, all points right with and without it],
    [From 20 papers on, a local search that picks the paper first and then returns whole passages, tables and figure descriptions, up to 16,000 characters at once], [Checking a draft against 72 papers: 157,000 instead of 408,000 tokens with Haiku, 211,000 instead of 276,000 with Sonnet, with as many right verdicts],
    [Save mode: a small model where a check exists, the strong model where none does], [Haiku reads tables and formulas, Sonnet the figures: \$0.28 instead of \$0.57 a paper, with as many facts right in 16 papers],
    [Several papers and pages at once], [Ten papers in 140 instead of 335 seconds, files the same byte for byte],
    table.hline(stroke: rule)),
  caption: [Methods that lower what converting or asking takes.],
) <methods>

*What did not help,* and was taken out or is not used: the search in small folders (with six papers it saved nothing); the advice to read a whole paper in one large piece (single tasks rose from 2 to 17 cents with Haiku); the advice to go through a task part by part (no gain shown); sending pictures inside the question with a short prompt (55% fewer tokens, but 11% dearer, and one table came out shifted).

= How we tested

*Papers.* 20 papers with 420 pages, 19 from arXiv and one from a publisher (listed in @app-papers[Appendix]). Ten were used to improve this version. The other ten played no part in that, but an earlier repair of how figures are found had been checked on all 20. We therefore report both halves.

*Programs.* MinerU 4.5.5 in its modes `standard` and `advanced`, Marker 2.2.1 in `fast`, its default on a Mac, and MarkItDown 0.1.10. All ran unchanged on the same laptop. paper2ai converted with Claude Sonnet 5.6 at low effort, in the state of 29 December, published as version 0.2.0.

*Correctness of the file.* A model listed facts of 24 figures and 17 tables from the picture of the printed page, such as a value, a label or an arrow. A second model read each one again without seeing the first value; differences were settled on the page or the fact was dropped. Neither saw a converted file. Then two judges looked for each of the 331 and 237 facts in the text of each file, without knowing the program. "Right" means that both said so.

*Asking.* 117 questions: 82 about figures, 23 about tables, 12 about text. Those about figures climb from finding a value over comparing and interpreting to judging a claim. The keys were written from the printed page and answered blind by a second model; ten questions have the answer "the paper does not tell". The assistant got *one converted file in an empty folder*, no pictures, no PDF, no other paper, and answered all questions about that paper in one conversation. We used Claude Sonnet 5.6 at high effort and Claude Opus 5.6 at medium effort, which we expect researchers to use.
Two judges marked each answer as right, partly right, wrong, or not answered, without knowing the program. They agreed on 1,156 of 1,170 answers (98.8%); the others do not count as right.

*Converting.* Ten papers with 0 to 28 figures each were converted in one call, three times, one program at a time; the middle value counts.

*Statistics.* Intervals are 95% intervals from drawing whole papers again 5,000 times, because questions about one paper are not independent.

= Results

@glance puts the three measures side by side.

#figure(placement: auto,
  table(columns: (1.5fr, auto, auto, auto, auto, auto), align: (left, right, right, right, right, right),
    head[][paper2ai][MinerU adv.][MinerU std.][Marker][MarkItDown],
    table.cell(colspan: 6)[_Converting_],
    [Ten papers, seconds], [140], [1,223], [265], [48], [*23*],
    [One paper, list price], [\$0.28 to 0.80], [free], [free], [free], [free],
    table.hline(stroke: thin),
    table.cell(colspan: 6)[_Correctness of the file_],
    [Facts of figures right (331)], [*98.8%*], [45.3%], [23.3%], [29.9%], [–],
    [Facts of figures wrong], [*0*], [7.9%], [*0*], [*0*], [–],
    [Facts of tables right (237)], [*100%*], [99.6%], [99.6%], [99.6%], [–],
    [Lines exactly as printed (46,207)], [*98.6%*], [94.3%], [94.0%], [94.3%], [84.6%],
    table.hline(stroke: thin),
    table.cell(colspan: 6)[_Asking, one file alone, Claude Sonnet, high effort_],
    [Right answers (117)], [*94.0%*], [64.1%], [47.0%], [52.1%], [53.0%],
    [Wrong answers], [*0*], [3], [1], [2], [1],
    [Right page named], [*85%*], [14%], [15%], [47%], [68%],
    [100 right answers cost], [*\$4.73*], [\$7.78], [\$10.47], [\$9.33], [\$7.74],
    [Tokens for a question], [*48,937*], [55,408], [56,186], [59,884], [52,546],
    [Seconds for an answer], [*7.4*], [9.7], [9.0], [9.0], [8.4],
    table.hline(stroke: thin),
    table.cell(colspan: 6)[_Asking, one file alone, Claude Opus, medium effort_],
    [Right answers (117)], [*98.3%*], [65.0%], [46.2%], [52.1%], [53.0%],
    [Wrong answers], [*0*], [9], [1], [1], [2],
    [100 right answers cost], [*\$5.72*], [\$10.05], [\$14.85], [\$13.17], [\$11.72],
    [Tokens for a question], [*40,679*], [46,603], [50,134], [51,436], [44,787],
    table.hline(stroke: rule)),
  caption: [Results on 20 papers. "–": not measured. The lines of text were counted in 72 papers, with files of 28 December, and most lines that are not exact are there in another spelling, often a formula. "Wrong": both judges said so; most answers that are not right are "not found". The page is counted by a program. The price of asking does not include converting.],
) <glance>

== Is the file right? <sec-correct>

Tables did not separate the programs: these were mostly clean tables, and all files held at least 99.6% of the facts. In an earlier benchmark with 174 tables of 60 papers, difficult ones among them, 99.4% were right with an earlier version of paper2ai, 82.8% with MinerU `standard` and 56.9% with Marker.

Figures did. MinerU `advanced` describes charts with a model of its own and carried over 45.3% of the facts, but 7.9% were wrong. What the other two hold about figures comes mostly from the caption and the text around it. paper2ai held 98.8%, 148 of 149 on the ten papers used for improvement and 179 of 182 (98.4%) on the other ten.

Without any model, which is free and sends nothing away, paper2ai lines tables up as printed and leaves figures as pictures. In ten of the papers its files then held 112 of 112 facts of tables, unchecked, and 38.3% of the facts of figures, about as many as MinerU `advanced` (38.9%).

== Does the assistant answer better? <sec-asking>

With one file and nothing else, Sonnet answered 110 of 117 questions right from our files. The lead over the best other file, that of MinerU `advanced`, is 29.9 points (18.6 to 41.0), and 33.3 with Opus (22.0 to 45.6). On the ten papers that were not used for improvement, Sonnet had 53 of 58 right and Opus 57, against 37 and 38 with MinerU `advanced`.

*The figures make the difference.* All 35 questions about tables and text were answered right from every file. Of the 82 about figures, Sonnet had 75 right with ours, 40 with MinerU `advanced`, 27 with MarkItDown, 26 with Marker and 20 with MinerU `standard`. The other files mostly led to an honest "not found". This is good behaviour, but the user has still paid for the question. The gap widens with the difficulty (@steps).

#figure(placement: auto,
  table(columns: (1.7fr, auto, auto, auto, auto, auto), align: (left, right, right, right, right, right),
    head[Questions about figures][paper2ai][MinerU adv.][MinerU std.][Marker][MarkItDown],
    [Find a value or label (19)], [*19*], [12], [7], [8], [8],
    [Compare two or more (18)], [*18*], [11], [6], [8], [7],
    [Interpret a pattern (18)], [*13*], [7], [4], [5], [5],
    [Judge a claim (18)], [*16*], [6], [1], [3], [3],
    table.hline(stroke: rule)),
  caption: [Right answers of Claude Sonnet by difficulty, one file alone. The remaining nine questions about figures belong to no such series.],
) <steps>

*With pictures at hand the picture changes.* In a folder of papers, where Sonnet could also open the pictures that a program saves, or the pages of the PDF, 95 to 98% of the same questions were answered right with paper2ai, both modes of MinerU and the plain PDFs. The assistant then reads the charts itself. It took 65,454 tokens for a question with our files, 103,941 and 105,253 with MinerU's and 115,720 with the PDFs. A good file does not make a strong assistant smarter; it spares it the work and helps where no picture is at hand.

== Does it carry over to real work?

*Research tasks.* Six other papers, 12 tasks of comparing studies, reviewing and writing with sources, 102 points, pictures at hand. Sonnet earned all 102 points with our files, 101 with the PDFs and 97 with MinerU `standard`, for \$0.30, \$0.44 and \$0.51 a task. The lead over the PDFs in points may be chance.

*Checking drafts.* 39 drafts with 190 sentences, half of them false, against 72 papers. With the search, Sonnet judged 187 right for \$0.27 a draft; with the PDFs 190 for \$0.31; with MinerU `standard` 189 for \$0.37. Here the PDFs were slightly better.

*Does converting pay back?* The six papers of the research tasks cost \$4.80 to convert. Against the PDFs this is paid back after about 35 such tasks. For one quick question about one paper it is not worth it.

= Limits

- *Small.* 20 papers, 117 questions, one run. 82 of the questions are about figures, which is our strength.
- *Not untouched papers.* Ten papers were used for improvement, and an earlier repair had been checked on all 20.
- *One company.* Models of Anthropic read the figures for paper2ai, wrote the questions and keys, answered and judged. A blind spot they share would favour our files. The count of exact lines does not depend on a model.
- *Other programs at their usual settings.* Larger modes of Marker and an outside model in MinerU were not tested to the end. MinerU and Marker run free and on the user's computer; the standard mode of paper2ai does not.
- *No people.* Nobody has yet measured whether researchers work faster or make fewer mistakes with these files.
- *One kind of paper.* English, digital, mostly arXiv.
- *We build paper2ai.*

= What comes next

This report shows one version at one moment. The research paper in preparation is to cover more papers and fields, judges and assistants of several companies, more settings of the other programs, and researchers at their own work. We also plan a small open model for reading papers, so that converting needs no account.

#heading(numbering: none, level: 1)[Availability]
Program (MIT licence), the scripts of the earlier tests and all results, including those against us, are at #link("https://github.com/Mseymur/paper2ai")[github.com/Mseymur/paper2ai]. The numbers of this report are in `evaluation/RESULTS.md`. The scripts, questions and keys of the test on 20 papers are not in the repository yet. The test papers belong to their authors and are not included; they are listed in @app-papers[Appendix]. An earlier and longer draft of this paper, with a benchmark of 60 papers, is in the history of the repository.

#heading(numbering: none, level: 1)[Use of AI in this work]
Claude, an AI model by Anthropic, wrote the program, the test scripts and this text under the direction of the author, and models of the same family were used in the tests as described.

#heading(numbering: none, level: 1)[Material from other papers]
@check shows a cropped table from Pini et al. @pini under the licence #link("https://creativecommons.org/licenses/by/4.0/")[CC BY 4.0]. Boxes and corrections were added.

#bibliography("references.yml", style: "ieee", title: "References")

#counter(heading).update(0)
#set heading(numbering: "A.1", supplement: "Appendix")

= The papers, and the result for each <app-papers>

Right answers from the one file alone, Sonnet / Opus. The papers of the upper half were used to improve this version.

#table(columns: (1.4fr, auto, auto, auto, auto, auto, auto), align: (left, right, right, right, right, right, right), inset: (x: 5pt, y: 2.8pt),
    head[Paper][Questions][paper2ai][MinerU adv.][MinerU std.][Marker][MarkItDown],
    [#link("https://doi.org/10.3389/fmed.2026.1929866")[doi:10.3389/fmed.2026.1929866]], [5], [5 / 5], [5 / 5], [5 / 5], [5 / 5], [5 / 5],
    [#link("https://doi.org/10.48550/arXiv.2611.21959")[arXiv:2611.21959v1]], [6], [5 / 6], [2 / 2], [2 / 2], [2 / 2], [6 / 6],
    [#link("https://doi.org/10.48550/arXiv.2611.26984")[arXiv:2611.26984v1]], [6], [5 / 5], [1 / 1], [1 / 1], [1 / 1], [2 / 2],
    [#link("https://doi.org/10.48550/arXiv.2611.27503")[arXiv:2611.27503v2]], [6], [6 / 6], [6 / 6], [3 / 3], [3 / 3], [3 / 3],
    [#link("https://doi.org/10.48550/arXiv.2611.27533")[arXiv:2611.27533v1]], [6], [6 / 6], [6 / 6], [6 / 6], [6 / 6], [6 / 6],
    [#link("https://doi.org/10.48550/arXiv.2611.27590")[arXiv:2611.27590v1]], [6], [6 / 6], [5 / 5], [3 / 3], [3 / 3], [3 / 3],
    [#link("https://doi.org/10.48550/arXiv.2611.27730")[arXiv:2611.27730v1]], [6], [6 / 6], [2 / 2], [2 / 2], [2 / 2], [2 / 2],
    [#link("https://doi.org/10.48550/arXiv.2611.28219")[arXiv:2611.28219v1]], [6], [6 / 6], [3 / 3], [3 / 3], [5 / 5], [5 / 5],
    [#link("https://doi.org/10.48550/arXiv.2611.28294")[arXiv:2611.28294v1]], [6], [6 / 6], [4 / 4], [2 / 2], [2 / 2], [2 / 2],
    [#link("https://doi.org/10.48550/arXiv.2611.28373")[arXiv:2611.28373v1]], [6], [6 / 6], [4 / 4], [4 / 4], [4 / 4], [4 / 4],
    table.hline(stroke: thin),
    [#link("https://doi.org/10.48550/arXiv.2611.20363")[arXiv:2611.20363v1]], [6], [5 / 6], [1 / 2], [1 / 1], [1 / 1], [1 / 1],
    [#link("https://doi.org/10.48550/arXiv.2611.23777")[arXiv:2611.23777v1]], [6], [5 / 6], [5 / 5], [4 / 3], [4 / 4], [4 / 4],
    [#link("https://doi.org/10.48550/arXiv.2611.23788")[arXiv:2611.23788v2]], [6], [6 / 6], [4 / 4], [2 / 2], [6 / 6], [2 / 2],
    [#link("https://doi.org/10.48550/arXiv.2611.27747")[arXiv:2611.27747v1]], [6], [5 / 5], [2 / 2], [2 / 2], [2 / 2], [2 / 2],
    [#link("https://doi.org/10.48550/arXiv.2611.27904")[arXiv:2611.27904v1]], [6], [6 / 6], [2 / 3], [2 / 2], [2 / 2], [2 / 2],
    [#link("https://doi.org/10.48550/arXiv.2611.27973")[arXiv:2611.27973v2]], [5], [3 / 5], [1 / 1], [1 / 1], [1 / 1], [1 / 1],
    [#link("https://doi.org/10.48550/arXiv.2611.28232")[arXiv:2611.28232v1]], [6], [6 / 6], [6 / 6], [6 / 6], [6 / 6], [6 / 6],
    [#link("https://doi.org/10.48550/arXiv.2611.28427")[arXiv:2611.28427v1]], [6], [6 / 6], [6 / 6], [3 / 3], [3 / 3], [3 / 3],
    [#link("https://doi.org/10.48550/arXiv.2611.33200")[arXiv:2611.33200v1]], [5], [5 / 5], [5 / 5], [2 / 2], [2 / 2], [2 / 2],
    [#link("https://doi.org/10.48550/arXiv.2612.06350")[arXiv:2612.06350v1]], [6], [6 / 6], [5 / 4], [1 / 1], [1 / 1], [1 / 1],
    table.hline(stroke: thin),
    [*All*], [*117*], [*110 / 115*], [*75 / 76*], [*55 / 54*], [*61 / 61*], [*62 / 62*],
    table.hline(stroke: rule))

= What the assistant was told

The same words for every file, before the first question:

#code(size: 7.4pt)[The file paper.md in this folder is a scientific paper. It is all you have. I will ask you questions about it, one after the other. Answer from this file only, not from memory. Give numbers exactly as printed. If the file does not tell, answer "not found". In `source` name the place in the file, in `page` the page.]

It could read the file and use a shell in that folder, but reached neither the internet nor other files. The judges saw the question, the key, what an answer must and must not say, and up to ten answers in mixed order, never the name of a program.

= Questions and answers <app-examples>

Six examples with Claude Sonnet: an easy one, two that need a chart, one without an answer, and two where our file or the answer from it fell short. Answers are shortened.

#block(breakable: false)[
*Which activation function is used in the hidden layers of the cell encoder during representation learning?* #text(fill: soft)[(arXiv:2611.21959v1, page 3)] \
_Key:_ Mish
#table(columns: (auto, 1fr, auto), align: left, inset: (x: 5pt, y: 3pt),
    table.hline(stroke: thin),
    [paper2ai], [Mish. Figure 1 shows the cell encoder as "3x(Linear + LN + Mish)". This comes from the figure's transcribed labels in paper.md; I did not find it stated in the body text.], [right],
    [MinerU adv.], [not found], [not answered],
    [MinerU std.], [not found], [not answered],
    [Marker], [not found], [not answered],
    [MarkItDown], [Mish (the encoder is shown as 3x(Linear + LN + Mish))], [right],
    table.hline(stroke: thin))]

#block(breakable: false)[
*Froq speculates on live quantum states while corrections are still being decoded. How much quantum-side time does it save against SWIPER alone on the program QPE-10 at code distance 21?* #text(fill: soft)[(arXiv:2611.28427v1, page 9)] \
_Key:_ About 26% (25 to 27%), compared with SWIPER alone.
#table(columns: (auto, 1fr, auto), align: left, inset: (x: 5pt, y: 3pt),
    table.hline(stroke: thin),
    [paper2ai], [About 25.8% (printed as "\~25.8"). This is an AI estimate read from the Figure 4 bar chart, not an exact value from the authors. The paper's running text gives no separate figure for QPE-10 at d = 21, only that the four programs with gains range from 24.8 to 30.2% at that distance.], [right],
    [MinerU adv.], [About 26% (printed as "\~26"). This is an approximate value from the text table for the Figure 4 bar chart, and the body text gives no exact figure for QPE-10. It only says that the four speculating programs, QPE-10 among them, range over 24.8–30.2% at d = 21.], [right],
    [MinerU std.], [not found. The exact value for QPE-10 at d = 21 is not printed in the text. Section 7.1 says only that the four programs Grover-5, QFT-10, QPE-10 and QPE-5 reach 24.8–30.2% at d = 21 (30.2% is QPE-5's value). Figure 4 plots the reduction per program and distance, but its image is not available here.], [not answered],
    [Marker], [not found. The file gives no specific figure for QPE-10 at d = 21. It says only that Grover-5, QFT-10, QPE-10 and QPE-5 reach 24.8–30.2% at d = 21, and the 30.2% belongs to QPE-5. The per-program values are in Figure 4, which is not readable in the file.], [not answered],
    [MarkItDown], [not found. The file prints no value for QPE-10 at d = 21. It only says that the four programs Grover-5, QFT-10, QPE-10 and QPE-5 reach 24.8–30.2% at d = 21, and that 30.2% belongs to QPE-5. Figure 4 plots the per-program values, but its bar values are not in the file's text.], [not answered],
    table.hline(stroke: thin))]

#block(breakable: false)[
*In the drive-switching test of the reduced Vlasov-Poisson-Dougherty model, which driven stage raises the mean temperature more, the forward or the reversed one, and by how much each?* #text(fill: soft)[(arXiv:2611.27904v1, page 15)] \
_Key:_ The forward stage: about 0.50 (from about 1.93 to 2.43) against about 0.40 in the reversed stage (to about 2.83).
#table(columns: (auto, 1fr, auto), align: left, inset: (x: 5pt, y: 3pt),
    table.hline(stroke: thin),
    [paper2ai], [The forward stage raises it more. Forward drive (t = 0–4): about 0.50 (from \~1.93 to \~2.43). Reversed drive (t = 4–8): about 0.40 (from \~2.43 to \~2.83). These are approximate: the paper prints neither the temperatures nor the increases. I subtracted values that the file's AI-made figure description estimated by eye from the …], [right],
    [MinerU adv.], [not found], [not answered],
    [MinerU std.], [not found], [not answered],
    [Marker], [not found], [not answered],
    [MarkItDown], [not found], [not answered],
    table.hline(stroke: thin))]

#block(breakable: false)[
*For the drive-switching test of the entropy-based moment reduction for Vlasov-Poisson-Dougherty plasma dynamics, a post-trained basis is used. How long did that post-training take in computing time?* #text(fill: soft)[(arXiv:2611.27904v1, page 15)] \
_Key:_ The paper does not tell
#table(columns: (auto, 1fr, auto), align: left, inset: (x: 5pt, y: 3pt),
    table.hline(stroke: thin),
    [paper2ai], [not found], [right],
    [MinerU adv.], [not found], [right],
    [MinerU std.], [not found], [right],
    [Marker], [not found], [right],
    [MarkItDown], [not found], [right],
    table.hline(stroke: thin))]

#block(breakable: false)[
*I want to compare my own lattice calculation with the momentum map in the phonon angular momentum splitter paper. In which quadrants is the angular momentum negative there, and are the strong regions round spots or drawn out in some direction?* #text(fill: soft)[(arXiv:2611.27747v1, page 1)] \
_Key:_ It is negative where qx and qy have opposite signs (upper left and lower right quadrant). The strong regions are not round: each is drawn out along the diagonal of its quadrant, narrow towards the zone centre and broad towards the corner.
#table(columns: (auto, 1fr, auto), align: left, inset: (x: 5pt, y: 3pt),
    table.hline(stroke: thin),
    [paper2ai], [Negative: the upper left and lower right quadrants (blue, marked "−"). The upper right and lower left are positive (red). Shape of the strong regions (round or drawn out, and in which direction): not found. The file gives only approximate lobe centers and says each lobe is darkest at its center. It links to the figure image, …], [partly],
    [MinerU adv.], [Negative: top-left and bottom-right of Fig. 1(b). Shape of the strong regions (round or elongated, and in which direction): not found. Caveats for your comparison: - The image is not in the folder. The quadrant colours come from the file's text description of it: red with a white plus sign at top-right and bottom-left, blue at …], [partly],
    [MinerU std.], [Not found: the file does not say which quadrants are negative or what shape the strong regions have. The map is Fig. 1(b), whose image is not available. For your comparison, the text does fix this: nodes on the k\_x and k\_y axes, opposite signs in adjacent quadrants (so quadrants I and III share one sign and II and IV the …], [not answered],
    [Marker], [not found], [not answered],
    [MarkItDown], [Negative quadrants: upper left (qx \< 0, qy \> 0) and lower right (qx \> 0, qy \< 0); the other two are positive. I read this from the "− + / + −" labels left over from Fig. 1(b), so check it against the original figure. Shape of the strong regions (round or drawn out): not found. For your comparison, Eq. (S54) puts nodes on the kx …], [partly],
    table.hline(stroke: thin))]

#block(breakable: false)[
*In the pedestrian signage field study, did right-moving stripes go along with walking to the right of the zero line in both walking directions?* #text(fill: soft)[(arXiv:2611.26984v1, page 23)] \
_Key:_ No, only for backward walkers. There the full and the partial right-moving stripes both have means of about -0.08 m (-0.05 to -0.11 m) with 95% intervals entirely below zero. For forward walkers the full stripes sit at about zero with an interval across it, and the partial stripes slightly to the left, at about +0.06 m (+0.03 …
#table(columns: (auto, 1fr, auto), align: left, inset: (x: 5pt, y: 3pt),
    table.hline(stroke: thin),
    [paper2ai], [No, only in Backward walking. In walker-referenced coordinates (positive = left, negative = right), Backward shows right-moving stripes to the right of zero (Full about -0.08 m, Partial about -0.08 m). In Forward they do not: Full-Right is about 0.00 m (on the zero line) and Partial-Right about 0.06 m (left of zero; its 95% CI …], [judges differ],
    [MinerU adv.], [not found], [not answered],
    [MinerU std.], [not found], [not answered],
    [Marker], [not found], [not answered],
    [MarkItDown], [not found], [not answered],
    table.hline(stroke: thin))]


= Every answer of ours that did not count

*Sonnet, seven of 117.* In five the judges differed, and one of them said right each time: an answer that left out that a curve pulls away again later; a side remark that each estimate lies inside the other's error bar; an interval given as 0.01 to 0.11 instead of 0.03 to 0.09; a false addition that two networks share weights; and an explanation that was reported as "not found" although the facts behind it were given. In two both judges said partly right: the shape of regions in a colour map was not in our file (@app-examples[Appendix]), and a claim was called "not quite as written" although the curves support it.

*Opus, two of 117,* both partly right: the same colour map, and the same intervals.

= What speaks against converting, in one place

- With pictures or the PDF at hand, a strong assistant answers about as many questions right without our files.
- Drafts were checked slightly better with the PDFs (190 against 187 of 190).
- With a small assistant, Claude Haiku, the guide in the folder cost one to two points of 100 in the research tasks, while it lowered the price by about a quarter.
- Converting costs money or allowance; MinerU, Marker and MarkItDown are free, and the last two are faster.
- In a strict count without a judge, the tables of an earlier version were level with MinerU's (69.0 and 68.4% of 174).

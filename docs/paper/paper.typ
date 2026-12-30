// Build: typst compile --root . docs/paper/paper.typ
// Every measured number comes from evaluation/RESULTS.md; every example is real output. Every threshold is a constant of the code.
// Pictures: docs/images/draw.py, docs/paper/draw_page.py
#set document(title: "paper2ai: Making Academic Papers Readable for AI Assistants", author: "Seymur Mammadov", date: datetime(year: 2026, month: 12, day: 30))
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
  #text(size: 12pt)[Technical report: how the conversion, the check and the search work, and what they achieve]
  #v(0.2em)
  Seymur Mammadov \
  #text(fill: soft)[30 December 2026 · program version 0.2.0]
]
#let steps(body) = block(width: 100%, stroke: (top: rule, bottom: rule), inset: (x: 4pt, y: 7pt), align(left, {
  set text(size: 9pt); set par(justify: false, leading: 0.55em); set enum(numbering: "1.a", full: false, indent: 2pt, spacing: 0.6em); body }))
#show figure.where(kind: "algorithm"): set figure.caption(position: top)
#set math.equation(numbering: "(1)")

#v(0.4em)
#block(inset: (x: 0.9cm))[
  #set text(size: 9.8pt)
  *Abstract.* AI assistants read scientific papers badly from PDFs: extracted text loses tables and figures, and page pictures have to be read again for every question. paper2ai converts a paper once into a Markdown file that an assistant reads instead of the PDF. This report explains how it works.
  Running text is copied from the PDF; except for scans and single unknown signs, it never passes through a model. A layout model of 137 MB splits each page into regions; only tables, figures and formulas go to a vision-language model, 0.83 requests a page in 72 papers. Each table is then compared with the words and positions stored in the PDF by an assignment algorithm that uses no model. Of 9,710 errors planted in tables of 72 papers, 0.8% passed this check, against 82% with a simple test whether each number is printed somewhere.
  Figures are written out as data, labels and relations. The files are laid out by a simple cost model of how assistants read, and a two-stage local search serves large folders.
  On 20 papers, 98.8% of 331 facts of figures were right in our files and 23 to 45% in those of MinerU and Marker. With one file and nothing else, Claude Sonnet answered 94.0% of 117 questions right, against 47 to 64% with the other converters. Ten papers take 140 seconds, or 35 without any AI. The tests are small, and models of one company converted, answered and judged.
]

= Introduction

A researcher who works with an AI assistant hands it papers as PDFs. A PDF describes where ink goes, not what a page says. It stores letters with positions, but no columns, no cells, and nothing about what a chart shows. An assistant can use it in two ways. It can extract the stored text: then columns mix, tables fall apart and figures vanish. Or it can look at pictures of the pages: then it sees everything, but pays for it again with every question.

A converter does this work once. Free converters such as MinerU @mineru @mineru25 and Marker @markerrepo carry over running text and clean tables well. Two problems remain. What a figure shows is mostly lost, although many questions are about it. And a vision-language model that copies a table can write a wrong digit that looks right @readrewrite, which nobody notices.

paper2ai is an open-source program that addresses both. Its design follows from four decisions:

+ *Copy what can be copied.* A model is asked about what exists solely as a picture or as an arrangement: tables, figures, formulas, scanned pages, and signs that the PDF stores without a name. This makes the text exact and the conversion fast and cheap (@sec-text[Sections] and @sec-speed[]).
+ *Check a model against a source that is not a model.* The PDF knows every printed word of a table and its place, but not the cells. The model knows the cells but can misread. The two are compared by an algorithm (@sec-check[Section]).
+ *Write figures out.* What a figure shows becomes text, with every estimated value marked as such (@sec-figures[Section]).
+ *Lay the file out for a reader that pays for each step.* A cost model of assistants explains why (@sec-cost[Section]).

*Contributions.* (1) A check of tables read by a model, stated as an assignment problem, with an ablation that shows which errors each part finds. (2) A pipeline with its parameters, small tests of its parts, and what did not work. (3) A comparison with three other converters that keeps apart what is usually mixed: the effort of converting, the correctness of the file, and the quality of answers.

= Related work

*Pipelines.* MinerU @mineru runs a chain of special models: layout, formula detection, formula recognition, tables and text recognition, followed by rules that put the pieces in order. Docling @docling is built in a similar way. Both take text from the PDF where it is usable, as we do. We use only one model of our own choice in the chain, for the layout, and leave every other reading to a general model that the user already has.

*Models that read pages.* Nougat @nougat and olmOCR @olmocr transcribe the whole page with one model. MinerU 2.5 @mineru25 splits the work: a model of 1.2 billion parameters first finds the layout on a small picture of the page, then reads each element from a crop in full resolution. We share this split, but running text normally never reaches a model, since the PDF already holds its letters.

*Finding errors.* A model's own confidence, or a second model, can point at doubtful places @consensus @carp. Comparing a reading with the stored text of the PDF is a different kind of evidence, because the two fail in different ways. quotable @quotable does this for single tables, and we do not claim the idea. What we describe here is an algorithm that also checks the _place_ of each value, tells merged rows from wrapped lines, and is measured by planted errors.

= Overview <sec-overview>

@pipeline shows the stages. We use a few words in one sense throughout. The _stored words_ are the words with positions that the PDF holds; they can differ from what is printed. The _reader_ is the vision-language model that reads pictures during conversion, here Claude Sonnet 5.6 at low effort unless we say otherwise. The _assistant_ is the AI that later works with the file. The _check_ is the comparison of a table with the stored words.

#figure(placement: auto,
  image("../images/pipeline-light.svg", width: 100%),
  caption: [How a paper is converted.],
) <pipeline>

The program is written in Python (about 8,800 lines) and runs on the user's computer without a graphics card. PDFium @pdfium supplies letters and page pictures, PP-DocLayoutV4 @layout the regions of a page. The reader is reached through the command-line app of an AI that the user is signed in to, through a key, or on a server of their own. Without a reader the program still works; tables are then lined up as printed and figures stay pictures.

*Three measures.* We name one with every number. _Converting_ is what it takes to make a file: time, tokens, price, once for each paper. _Correctness of the file_ asks whether it says the same as the printed page; no question is asked. _Asking_ is what happens later: an assistant answers from the file, and the answer is right or not. A right answer does not prove a right file, since an assistant may open a picture or see through a mistake.

= From page to regions

== Text layer <sec-text>

PDFium returns the letters of a page with their boxes, font and size. We rebuild words and lines from the stored spaces and from geometry. Two neighbouring letters belong to one word if their baselines differ by less than 0.15 and the gap between them is below 0.18 of the type size. A change of size by more than 12% ends the word but not the group: small print glued to a word becomes a raised or lowered sign, so that 10#super[5] does not turn into 105.

Words are then joined to paragraphs over columns and pages. Whether "self-" and "report" at a line end form "self-report" or "selfreport" is decided by the paper itself: a vocabulary of all words that occur inside its lines.

A PDF can store something other than what it shows. Three cases matter:

- *Letters under a false name.* Symbol fonts store "μ" as "l" or a minus sign as "2". Known fonts are translated by fixed tables. In others the shape gives the font away: an "m" that hangs below the line cannot be an "m", so the letters of this font are not believed. What is unknown is marked and cut out, and the reader supplies only that sign.
- *Invisible text.* Left-over versions of a drawing or instructions hidden for an AI would end up in the file. We draw the page and look at the place of each letter: where the picture has less contrast than 12 of 255 steps, or the letter lies outside its clipping path, it is left out and reported.
- *Scans.* A page with fewer than 15 stored words where the layout shows text, with more than 30% unknown letters, or whose stored text is invisible (the output of an old scanning program), is read by the model as a whole. Nothing can confirm such a page, and the file says so.

== Layout and reading order

The page is drawn at 108 dots per inch, scaled to 800 × 800 pixels and given to PP-DocLayoutV4, a detection network with 25 classes of regions. It runs on two cores of the processor in about 0.3 s a page. Regions with a score above 0.5 are kept.

Figures need more care, because the network often hesitates between "chart" and "image" and gives both a low score. We therefore add up the votes for one place. For each weak region the best scores of the visual classes that overlap it by more than 0.7 (intersection over union) are summed, and the region is kept if the sum exceeds 0.5, it is not already covered, and it holds little running text.

For the reading order the network gives two scores for each pair of regions: $s_(i j)$, that $j$ directly follows $i$, and $p_(i j)$, that $i$ comes somewhere before $j$. As its authors do, we link regions along the highest $s_(i j)$ first, skip a link that would close a loop, and sort the resulting chains by $p$.

#figure(placement: auto,
  grid(columns: (1.25fr, 1fr), gutter: 8pt,
    box(clip: true, inset: (x: -9pt, y: -8pt), image("figures/page.png", width: 100%)),
    align(top + left, code(size: 5.7pt, raw(read("figures/page.txt"))))),
  caption: [Left: a page as the layout step sees it, numbered in reading order. Green regions are copied from the stored text, the yellow table, the blue formulas and the pink figure go to the reader, grey ones are left out as page furniture. The other parts of the figure (23, 25 and the arrows) are joined to it later. Right: what the file says, shortened at "…", else sign by sign. Two faults are visible: the letters μ and σ, which this PDF stores without a name, stayed unread ("�"), and the caption of the figure was not recognised as such. Page 10 of Huaman Asencio et al. @mango, CC BY 4.0, boxes added.],
) <page>

== Figures, captions and edges

A figure is seldom one region. Panels, legends and titles have to come together, or the reader sees curves without a legend. Each table or figure region $r$ takes the caption $c$ with the lowest cost

$ "cost"(r, c) = d(r, c) &+ 0.06 dot.c [c "names the other kind"] \
  &+ 0.03 dot.c [c "stands on the unusual side"] \
  &+ 0.2 dot.c [c "stands in the next column"], $

where $[dot]$ is 1 if the statement holds and 0 otherwise, $d$ is the distance as a share of the page height and a cost above 0.15 means "no caption". The usual side is learned from the page itself. Regions with the same caption become one figure; panels without one join the nearest figure within 0.06. Finally each side of a figure is moved outwards over anything drawn close to it, until it meets a strip of white 0.02 of the page high or another region, and by no more than 0.12, because the network often cuts off a colour bar or an axis title.

*Running heads* are not dropped by label alone. A line that the network calls a header or footer stays if no other page has it, or if it names the journal, volume or DOI on the first page; there, short labels go. Unlabelled lines at the edge are dropped if they repeat in the same place on three pages or more, and the first copy stays. Every dropped line is listed in a report. Page numbers are used: the program finds the labels in the margins that count upwards with the pages, so that a file can say "page 5, printed 2121".

= Reading and checking tables <sec-check>

== What the reader is asked

The reader gets a crop of the table at 300 dots per inch (at most 2,000 pixels on the long side) and the stored words of that area, line by line. It is told to take the spelling from the words and the arrangement from the picture, and returns HTML with `rowspan` and `colspan` inside a fixed JSON schema. HTML is only the exchange format; the file holds plain Markdown.

== The check as an assignment problem

Let $W$ be the stored words in the area of the table, each with a box, and $C$ the cells that the reader returned, each with its text and its rows and columns. A right table allows an assignment $a: W -> C$ with four properties:

+ *Nothing lost.* Every word in $W$ is assigned.
+ *Nothing added.* The words assigned to a cell spell its whole text.
+ *In its place.* The words of a cell stand where the other cells of its row and column stand, and in the same order.
+ *Not merged.* No cell holds what is printed as two rows or two columns.

We look for $a$ and report which property fails and where. The check uses no model and no learned weights.

*Comparing text.* Words and cells are compared after a normalisation $N$ that removes what is only typography: Unicode variants, upper and lower case, spaces, and hyphens inside words. It keeps what changes a value: digits, letters, decimal points, stars, and a minus sign, which it tells from the dash of a range by what stands before it.

*Building the assignment.* "0.12" may stand in five cells. The more text a piece has, the fewer cells it fits, so the search goes from large pieces to small ones (@verify). First come cells whose whole text occurs on the page exactly as often as in the table, unique ones first. They show where rows and columns lie. Then come phrases, and last single words. A piece that fits several cells goes to the nearest, by

$ D(w, c) = 2 dot.c g(w_y, B_"row"(c)) + g(w_x, B_"col"(c)), \
  g(x, B) = op("median")_(b in B) ( "gap"(x, b) + 0.01 dot.c abs(m(x) - m(b)) ), $

where $B_"row"(c)$ and $B_"col"(c)$ are the vertical and horizontal extents of the cells already placed in that row and column, "gap" is the empty distance between two extents, and $m$ is the middle. Rows count double, because they lie closer together than columns. This step runs twice: the first round shows roughly where everything is, the second uses it.

#figure(placement: auto, kind: "algorithm", supplement: [Algorithm],
  steps[
    *Input:* cells $C$, stored words $W$, lines drawn in the picture $L$ #h(1fr) *Output:* faults $F$, hints $H$
    + $U <- W$; #h(4pt) every cell is open with its text $N(c)$
    + *for each* text $t$ of whole cells, rarest first, longest first: *if* $t$ occurs in $U$ as often as in $C$, assign these words by $D$ and remove them from $U$
    + *for* pieces *in* (phrases of $U$, single words of $U$):
      + assign each piece that fits exactly one place in one cell
      + assign the others by $D$, longest first; repeat once with the extents just found
    + *for* $w in U$: *if* one cell at the place of $w$ has a similar rest (ratio $>= 0.5$, lengths within 2), assign $w$ and note "reads otherwise"
    + move whole lines of $U$ above or below the table to its caption or notes
    + $F <-$ words left in $U$ (lost) $union$ rests of cells (added) $union$ words that read otherwise
    + $F <- F union$ cells that stand in another row or column, or in another order (@place)
    + $F <- F union$ dashes that stand alone and powers that differ
    + $H <-$ rows and columns that seem to hold two printed ones, judged by gaps and $L$; labels that hang into the next row
  ],
  caption: [The check of a table. No step asks a model.],
) <verify>

*Place.* For a word $w$ in row $i$, let $sigma_k (w)$ be the share of the other cells of row $k$ whose vertical extent overlaps that of $w$ by more than 30% of the smaller one. The word is misplaced if

$ sigma_i (w) < 0.5 quad "and" quad max_(k != i) sigma_k (w) > sigma_i (w), $ <place>

and likewise for columns. The rule is relative to the table itself, so it needs no assumption about row heights, and it tolerates slanted or uneven tables. A second test compares each pair of cells in a row or column: if the later one ends before the earlier one begins, they were swapped. It is needed in tables of one row or column, where no neighbour can give a swap away.

*Merged rows* are the hardest case, because every word is there. The evidence is geometric: a line drawn between two lines of text in one row; lines as far apart as the rows of this table usually are; several cells that begin a new line at the same height although the line above had room; two or more cells that hold twice as many values as is usual in their column. Merged columns show as a blank strip that runs down several lines.

== Faults, hints, and a second look

We distinguish a _fault_, which the stored words prove, from a _hint_, which only looks odd. Both are sent back to the reader once, as a list with row, column and reason (@check). After that a hint is settled by the reader's answer, and the file notes "looked at twice". A fault stays a fault. The better of the two answers is kept, by the number of faults and then of hints.

#figure(placement: auto,
  image("../images/check-light.svg", width: 100%),
  caption: [The check of a table. The wrong digit was planted for this picture. Table 3 of Pini et al. @pini, CC BY 4.0, cropped.],
) <check>

#figure(placement: auto,
  table(columns: (auto, 1fr), align: left, inset: (x: 5pt, y: 4pt),
    head[Faults, as a share of the words][What the file shows],
    [none], [the table, counted as _verified_],
    [up to 10%], [the table, _doubtful_, with a list of every cell in question and both readings],
    [10 to 50%], [the same, and the printed text line by line to compare],
    [more than 50%], [the printed text instead of the table],
    [no stored words], [the table, _unchecked_: it is a picture in the PDF],
    table.hline(stroke: rule)),
  caption: [What becomes of a table. Of 385 tables in 72 papers, 374 were verified, 9 doubtful and 2 unchecked.],
) <states>

*Neither source wins in silence.* A first version replaced the reader's text by the PDF's wherever the two disagreed. In 212 tables it had changed 36 cells, and all 36 were worse than before, since a PDF can store wrong letters. Today the PDF's version is taken only where both agree on the letters and differ in a gap, a dash or a raised position. A different digit, sign or plain letter is reported with both readings. Where the PDF has only lost an accent or a part of a joined letter, the reader's version stays, with a note.

= Figures, formulas and the calls to the model

== Figures <sec-figures>

For a figure there is nothing to copy. The reader returns a fixed structure: the kind of figure; its data as one table for each panel, each marked as _printed_, _estimated_ or _mixed_; relations such as "A -> B: label"; all other printed text; what it could not read; and a summary. Three details of the request matter.

- *The summary comes last.* A model writes its answer from beginning to end. With the summary at the end, it is written after the data and has to agree with them; at the start, the data would have to agree with a first impression.
- *It must go through every panel and series one by one,* and say what it left out. A value read off an axis gets a "\~" before the number.
- *It is told what the paper is about:* the title and abstract (up to 1,500 characters) and the sentences that mention the figure (up to 1,200), with the order to follow the picture where the two disagree.

A small check remains. If the figure is stored as a drawing, its numbers are stored words, and a number that the reader calls _printed_ but the PDF does not hold is named as doubtful.

== Formulas and single signs

Displayed formulas are cut out and put on one picture, up to eight with a number each, and come back as LaTeX. The set of letters, digits and signs is compared with the stored text; the arrangement cannot be, because the PDF does not store it. The report of a conversion therefore calls a formula _matching_, never _verified_, and the file warns if the digits differ. Unknown signs in running text are handled in the same way, four passages to a picture, and only the unknown sign is taken over.

== Where the time goes <sec-speed>

The pipeline avoids waiting instead of using faster models.

- *Fewer requests.* The 72 papers with 1,431 pages took 1,182 answers of the reader, 0.83 a page, with about 1,700 output tokens each. A model that transcribes pages has to write every word again.
- *Nothing waits for a picture.* As soon as a table or figure is cut out, its request starts, up to 12 at a time, while the next pages are drawn and analysed ahead. Formulas and single signs are collected first, to share requests. The page keeps a placeholder, and the document is put together at the end in the right order.
- *Papers side by side.* Up to three papers are converted at once, each in a process of its own because PDFium must not be shared between threads. The longest starts first, so that none is left to run alone at the end.
- *Nothing is asked twice.* Each answer is stored under a hash of model, request, schema and picture. A second conversion, or one after an update of the program, asks only what is new.

#figure(placement: auto,
  table(columns: (1.6fr, auto, auto, auto), align: (left, right, right, right),
    head[Ten papers, seconds][one after the other][side by side][gain],
    [paper2ai with Claude Sonnet], [327], [140 (125 to 164)], [2.3 times],
    [paper2ai without AI], [52], [35 (34 to 37)], [1.5 times],
    table.hline(stroke: thin),
    [MarkItDown], [], [23 (23 to 23)], [],
    [Marker, `fast`], [], [48 (44 to 55)], [],
    [MinerU, `standard`], [], [265 (249 to 266)], [],
    [MinerU, `advanced`], [], [1,223 (1,220 to 1,323)], [],
    table.hline(stroke: rule)),
  caption: [_Converting:_ time for ten papers together, middle and range of three runs on a MacBook Pro with M4 Pro (@sec-setup[Section]), with other tests running beside them; one after the other was run once. A single paper takes about 33 seconds with Sonnet and gains nothing from this.],
) <speed>

*Save mode* uses a small model where a check can catch its errors. Claude Haiku reads tables and formulas, and only what the check refuses goes on to Sonnet; for formulas this check is weak, since only wrong digits count. Figures go to Sonnet at once, because there is no check for them. The price of a paper falls from \$0.57 to \$0.28.

*Safety.* A paper is untrusted input. The app of Claude is started without tools except opening the one picture, without web search and without the user's settings. Google's Antigravity cannot be kept from opening other files, so an answer for which it did is thrown away. The text of the paper is declared to be data. Tags and image links in a paper are made harmless before they reach the file.

= A file for a reader that pays by the step

== A cost model of asking <sec-cost>

An assistant works in steps: list the folder, search, read some lines, answer. Before each step the whole conversation so far is read again. Let $K_0$ be the tokens at the start and $r_j$ those that step $j$ adds. A question answered in $n$ steps then reads

$ T = sum_(i=1)^n ( K_0 + sum_(j<i) r_j ) = n K_0 + sum_(j=1)^(n-1) (n - j) r_j . $ <cost>

In our recordings $K_0$ was about 17,000 tokens. Two things follow. One more step costs at least $K_0$, as much as 17,000 tokens of text that is read once. And text that arrives early is read again in every later step. So a file should let an assistant finish in _few_ steps, each with _enough_ but not everything. A shorter file as such hardly helps. Ours are in fact longer than those of the others, since descriptions of figures make up about 28% of their characters in the 72 papers.

== Layout of the file

- *One sentence on each line, one table row on each line.* Search tools return lines. A hit is then a whole statement and not a paragraph of twenty.
- *Merged cells are repeated* in every row and column they cover, so that a row found by a search can be understood alone. HTML tables would need 28% more characters where cells are merged.
- *A head* of a few lines states the result of the check and lists all headings, tables and figures with line and page.
- *Page marks* such as `<!-- page 5, printed 2121 -->` before the text of each page allow a citation without opening the PDF.
- *Origin is visible.* Everything a model wrote about a figure stands in quote lines; doubts stand directly below the table they concern.
- *Instructions travel with the files.* From two papers on, a folder gets a guide (`CLAUDE.md`, `AGENTS.md`) that AI apps read by themselves. It says how to search and that an estimated value gets no more exact by looking at the picture again.

== Search in large folders <sec-search>

With 72 papers an assistant spends most steps on finding the right one. From 20 papers on the program builds a full-text index (SQLite FTS5) and offers a command that returns whole passages. It works in two stages, because words such as "participants" occur in every paper of a field, and passages of different papers should not compete before the paper is chosen.

_Stage 1, papers._ For a question $q$ and $N$ papers, of which $n_t$ contain the word $t$ outside their reference list,

$ S(p) = sum_(t in q, t in p) ln(1 + N / (1 + n_t)) dot.c cases(2 quad "if" t "is in title, authors or journal of" p, 1 quad "otherwise.") $

If the best paper is 1.2 times better than the next, it is taken alone, otherwise the best three.

_Stage 2, passages._ A passage is a paragraph, a whole table with its caption, or a whole figure description. Within a paper it is ranked by BM25,

$ s(b) = sum_(t in q) "idf"_p (t) dot.c (f_(t,b) (k + 1)) / (f_(t,b) + k (1 - beta + beta dot.c abs(b) \/ overline(abs(b)))), quad k = 1.2, quad beta = 0.5, $

weighted by $S(p)$ relative to the best paper and tripled if the question names that table or figure by its number. The answer holds up to 12 passages and 16,000 characters, about 4,000 tokens: by @cost that is a quarter of what a further step costs. A quarter of this space is kept for running text, since figure descriptions would push it out otherwise. Of a table with more than 40 rows, the head and the 12 best rows are shown.

= Tests of the parts <sec-parts>

== Does the check find errors?

We took the 365 tables of the 72 papers that the check had verified at the first answer, planted up to two errors of each of 27 kinds, as far as a table allows them, and ran the check again. Then we switched off one part at a time. No model takes part, so the test can be repeated at no cost (`evaluation/ablate_check.py`).

#figure(placement: auto,
  table(columns: (1.75fr, auto, auto, auto, auto, auto), align: (left, right, right, right, right, right),
    head[Errors that passed unnoticed][Value changed][Lost or added][Wrong place][Merged][All],
    [_Planted_], [2,700], [2,754], [2,190], [2,066], [9,710],
    table.hline(stroke: thin),
    [*All parts on*], [*9*], [*13*], [*6*], [*45*], [*73 (0.8%)*],
    [Without looking for lost words], [22], [*1,826*], [6], [46], [1,900 (19.6%)],
    [Without looking for added text], [*532*], [13], [6], [45], [596 (6.1%)],
    [Without comparing disputed words], [*803*], [13], [6], [45], [867 (8.9%)],
    [Without the test of the place], [9], [13], [*2,130*], [48], [2,200 (22.7%)],
    [Without lone dashes and powers], [9], [*131*], [6], [47], [193 (2.0%)],
    [Without the test for merged rows], [9], [13], [6], [*1,704*], [1,732 (17.8%)],
    table.hline(stroke: thin),
    [Simple test: is every number printed somewhere?], [1,263], [2,626], [2,090], [1,976], [7,955 (81.9%)],
    table.hline(stroke: rule)),
  caption: [Ablation of the check. Bold: the errors that a part is there for. Planted in the 365 tables of 72 papers that were verified at the first answer. "Merged" includes merged columns. The simple test also refused 17 of the 365 tables as they were.],
) <ablation>

@ablation shows three things. The parts hardly overlap: each one, switched off, lets through errors of one kind, and the other columns hardly change. The simple test, which asks whether every number of a table is printed somewhere in its area, misses four of five errors, because a value that is lost, swapped or merged is still printed somewhere. And merged rows remain the weakest point, with 45 of 2,066 unnoticed.

Of the 9,710 errors, the check refused 5,989 outright and asked about 2,399 as a hint or accepted them with a note that names what only the model says. In 1,249 cases, mostly a lost dash or a digit that was raised by mistake, it silently put back what the PDF holds. The tables themselves are tables the check had accepted, and some of the papers had been used to improve the program, so new papers may fare worse.

*What "verified" was worth on new papers.* In two earlier tests with 349 tables of papers not seen before, 318 of the 324 tables without a warning were right (98.1%). Of 25 warnings, 5 stood at a wrong table. A warning means "look here", not "this is wrong". Verified means that text and place agree with the PDF. A value that is printed once and that the reader spread over several rows is caught only in part.

*The second look* mostly confirms. When we sent planted errors back, Sonnet corrected 39 of 40 and Haiku 35. On real tables, however, 80 of 82 second answers of Sonnet were the same as the first. With a strong reader the check mainly tells the user what was confirmed.

*Fewer rules found more.* In an earlier round we switched off 117 rules and conditions one at a time, over 1,660 stored answers and 6,618 planted errors. Twelve were removed and one narrowed: needless questions to the reader fell from 192 to 114 and missed errors from 57 to 38. Six further rules had never been needed by a real table, but came back after a second tester built errors that passed without them, such as "12 345" read as "123 45".

== Text, formulas and context

@parts collects smaller tests of the other parts. For formulas inside sentences the referee is not a model: arXiv shows most papers also as web pages made from the authors' LaTeX, which gives an answer key for free.

#figure(placement: auto,
  table(columns: (1fr, 1.25fr, 1.35fr), align: left, inset: (x: 5pt, y: 4.5pt),
    head[Part][Test][Result],
    [Words from geometry (@sec-text[Section])], [10,658 formulas inside sentences of 116 papers against the authors' own LaTeX], [98.45% right; 96.54% with the earlier rules made for single symptoms],
    [Nothing is lost], [213,912 lines of 227 papers looked up with another program, Poppler], [191 not found, none of them a visible sentence. The test itself notices 90% of deleted sentences],
    [Displayed formulas], [1,926 formulas of 95 papers, all signs present?], [98.1% with Sonnet, 96.8% with Haiku; MinerU 97.3%],
    [Context for figures], [52 figures read with and without abstract and mentions, judged blind], [8 instead of 14 wrong statements. A false claim given on purpose with 27 charts was never repeated],
    [Small model where a check exists], [15 tables with 209 facts, read by Haiku and by Sonnet], [all 209 right with both],
    [Layout on the processor], [12 pages, all cores], [0.17 s a page; 0.20 s on the graphics chip of the same laptop],
    table.hline(stroke: rule)),
  caption: [Tests of single parts. They were made at different times during development, partly on papers that had been used before, and are no substitute for the comparison in @sec-results[Section].],
) <parts>

== Does the layout of the file save tokens?

@methods lists what single parts of the file and the folder change for an assistant.

#figure(placement: auto,
  table(columns: (1.1fr, 1.6fr), align: left, inset: (x: 5pt, y: 4.5pt),
    head[Part][What it changed for asking],
    [Figures written out], [For 82 questions about figures with pictures at hand, Sonnet had pictures open for 36 with our files and for 79 with those of MinerU `advanced`. Over 101 questions of all kinds: 65,454 against 105,253 tokens each. Equally many right answers],
    [Contents with line numbers], [7% (Sonnet) and 15% (Haiku) fewer tokens],
    [Words on estimated values], [An earlier note, "check image before quoting", had sent the assistant to the pictures. Without it, pictures opened at nine first questions fell from 5 to 0],
    [Guide in the folder], [Research tasks with six papers, Sonnet: about 25% fewer tokens and 15% lower price, all points right with and without it],
    [Search], [Checking drafts against 72 papers: 211,000 instead of 276,000 tokens with Sonnet, 157,000 instead of 408,000 with Haiku, with as many right verdicts. The search had been repaired after a first try on the same drafts],
    table.hline(stroke: rule)),
  caption: [_Asking:_ what single parts of the file and folder change.],
) <methods>

*What did not help* and was taken out or is not used: the search in small folders (with six papers it saved nothing); the advice to read a whole paper in one piece (single tasks rose from 2 to 17 cents with Haiku), as @cost predicts; the advice to go through a task part by part; sending pictures inside the question with a short prompt (55% fewer tokens, but 11% dearer, and one table came out shifted); and a second model as a judge of bad scans, which marked nearly six right numbers for each wrong one.

= How we compared <sec-setup>

*Papers.* 20 papers with 420 pages, 19 from arXiv and one from a publisher (listed in @app-papers[Appendix]). Ten were used to improve this version. The other ten played no part in that, but an earlier repair of how figures are found had been checked on all 20. We therefore report both halves.

*Programs.* MinerU 4.5.5 in its modes `standard` and `advanced`, Marker 2.2.1 in `fast`, its default on a Mac, and MarkItDown 0.1.10. All ran unchanged. paper2ai converted with Claude Sonnet 5.6 at low effort, in the state of 29 December, published as version 0.2.0.

*Computer.* All programs ran on one MacBook Pro (Mac16,8) with an Apple M4 Pro chip: 14 processor cores (10 fast, 4 efficient), 20 graphics cores and 24 GB of shared memory, under macOS 27.0.1. paper2ai ran on Python 3.13 and uses the processor only; the others used whatever they choose by default on such a Mac. The models of Claude ran on the servers of Anthropic, so the times of paper2ai with AI also depend on the internet connection and on how busy these servers are. On a computer with a strong graphics card, MinerU and Marker may be much faster.

*Correctness of the file.* A model listed facts of 24 figures and 17 tables from the picture of the printed page, such as a value, a label or an arrow. A second model read each one again without seeing the first value; differences were settled on the page or the fact was dropped. Neither saw a converted file. Then two judges looked for each of the 331 and 237 facts in the text of each file, without knowing the program. "Right" means that both said so.

*Asking.* 117 questions: 82 about figures, 23 about tables, 12 about text. Those about figures climb from finding a value over comparing and interpreting to judging a claim. The keys were written from the printed page and answered blind by a second model; ten questions have the answer "the paper does not tell". The assistant got *one converted file in an empty folder*, no pictures, no PDF, no other paper, and answered all questions about that paper in one conversation. We used Claude Sonnet 5.6 at high effort and Claude Opus 5.6 at medium effort, which we expect researchers to use.
Two judges marked each answer as right, partly right, wrong, or not answered, without knowing the program. They agreed on 1,156 of 1,170 answers (98.8%); the others do not count as right.

*Converting.* Ten papers with 198 pages together and 0 to 28 figures each were converted in one call, three times, one program at a time but with other tests running beside it; the middle value counts.

*Why dollars.* Tokens of different models cannot be added up: at list prices, a token of Claude Haiku costs about a twentieth of one of Claude Sonnet, and a token that is read again about a tenth of a new one. We therefore also give what the same work costs at the list prices of the API. Users with a subscription pay nothing extra.

*Statistics.* Intervals are 95% intervals from drawing whole papers again 5,000 times, because questions about one paper are not independent.

= Results <sec-results>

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

*From the file to the answer.* Why does the file make such a difference? We looked up in the text of each file the 74 points that the questions about figures need. @chain follows them: what stands in the file, what of it a question needs, and what is answered in the end. The three rise together. The assistant is the same in all rows, which points to the content of the file as the limit.

#figure(placement: auto,
  table(columns: (1.3fr, 1fr, 1fr, 1fr), align: (left, right, right, right),
    head[][Facts of figures in the file (331)][Points needed, in the file (74)][Figure questions right (82)],
    [paper2ai], [*98.8%*], [*98.6%*], [*91.5%*],
    [MinerU `advanced`], [45.3%], [43.2%], [48.8%],
    [Marker `fast`], [29.9%], [12.2%], [31.7%],
    [MinerU `standard`], [23.3%], [10.8%], [24.4%],
    table.hline(stroke: rule)),
  caption: [From correctness of the file (first two columns) to asking (last column), one file alone, Claude Sonnet. Some questions can also be answered from the caption and the running text, which is why the last column can exceed the second.],
) <chain>

*With pictures at hand the picture changes.* In a folder of papers, where Sonnet could also open the pictures that a program saves, or the pages of the PDF, 95 to 98% of the same questions were answered right with paper2ai, both modes of MinerU and the plain PDFs. The assistant then reads the charts itself. It took 65,454 tokens for a question with our files, 103,941 and 105,253 with MinerU's and 115,720 with the PDFs. A good file does not make a strong assistant smarter; it spares it the work and helps where no picture is at hand.

== Does it carry over to real work?

*Research tasks.* Six other papers, 12 tasks of comparing studies, reviewing and writing with sources, 102 points, pictures at hand. Sonnet earned all 102 points with our files, 101 with the PDFs and 97 with MinerU `standard`, for \$0.30, \$0.44 and \$0.51 a task. The lead over the PDFs in points may be chance.

*Checking drafts.* 39 drafts with 190 sentences, half of them false, against 72 papers. With the search, Sonnet judged 187 right for \$0.27 a draft; with the PDFs 190 for \$0.31; with MinerU `standard` 189 for \$0.37. Here the PDFs were slightly better.

*Does converting pay back?* The six papers of the research tasks cost \$4.80 to convert. Against the PDFs this is paid back after about 35 such tasks. For one quick question about one paper it is not worth it.

= Limits

- *No check for figures.* What is read off an axis is an estimate and is marked as such, but nothing confirms it. The check of tables needs words stored in the PDF; on scans it has nothing to compare with.
- *Parts were tested while building.* The numbers in @sec-parts[Section] come from several versions of the program and partly from papers it was improved on.
- *Small.* 20 papers, 117 questions, one run. 82 of the questions are about figures, which is our strength.
- *Not untouched papers.* Ten papers were used for improvement, and an earlier repair had been checked on all 20.
- *One company.* Models of Anthropic read the figures for paper2ai, wrote the questions and keys, answered and judged. A blind spot they share would favour our files. The count of exact lines does not depend on a model.
- *Other programs at their usual settings.* Larger modes of Marker and an outside model in MinerU were not tested to the end. MinerU and Marker run free and on the user's computer; the standard mode of paper2ai does not.
- *No people.* Nobody has yet measured whether researchers work faster or make fewer mistakes with these files.
- *One kind of paper.* English, digital, mostly arXiv.
- *We build paper2ai.*

= What comes next

This report shows one version at one moment. On the technical side the next steps follow from the tests: merged rows, the caption that a page like @page loses, letters without a name, and a check for figures, which have none yet. A second reading by an independent model is the obvious candidate. The research paper in preparation is to cover more papers and fields, judges and assistants of several companies, more settings of the other programs, and researchers at their own work. We also plan a small open model for reading papers, so that converting needs no account.

#heading(numbering: none, level: 1)[Availability]
Program (MIT licence), the scripts of the earlier tests and all results, including those against us, are at #link("https://github.com/Mseymur/paper2ai")[github.com/Mseymur/paper2ai]. The numbers of this report are in `evaluation/RESULTS.md`. The scripts, questions and keys of the test on 20 papers are not in the repository yet. The test papers belong to their authors and are not included; they are listed in @app-papers[Appendix]. `evaluation/ablate_check.py` repeats @ablation for papers of your own. An earlier draft with a benchmark of 60 papers is in the history of the repository.

#heading(numbering: none, level: 1)[Use of AI in this work]
Claude, an AI model by Anthropic, wrote the program, the test scripts and this text under the direction of the author, and models of the same family were used in the tests as described.

#heading(numbering: none, level: 1)[Material from other papers]
@check shows a cropped table from Pini et al. @pini under the licence #link("https://creativecommons.org/licenses/by/4.0/")[CC BY 4.0]. Boxes and corrections were added. @page shows page 10 of Huaman Asencio et al. @mango under the same licence, with boxes and numbers added, and parts of its converted text.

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

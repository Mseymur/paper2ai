# Decisions, and why

Newest first. The research behind them is in [RESEARCH.md](RESEARCH.md), the numbers in
[../evaluation/RESULTS.md](../evaluation/RESULTS.md).

| Date | Decision | Why |
|---|---|---|
| 26 Dec 2026 | A film opens the README: six scenes of one idea each, about two real pages. It is an SVG that moves by CSS only, plays twice and then rests | GitHub shows no video player for a file in the repository, and sharp letters need no large file. It shows what others do not: a wrong digit that is found, and an answer that leads back to its page |
| 26 Dec 2026 | The page is a path of three questions (who reads, which papers, where they go), in colour and heavy type | People found it hard to connect an AI and add papers. One open question at a time, and one loud thing on the screen |
| 26 Dec 2026 | Papers are saved into a folder by the program itself, and only the folders are remembered. The page reads the papers from what lies in them | A download has to be found again. So papers from the terminal and from AI agents are listed too, and the list cannot claim what is not there |
| 26 Dec 2026 | A paper without a folder waits in `~/.paper2ai/unsaved` | Before, a finished paper was lost when the program was closed |
| 26 Dec 2026 | Taking a paper off the page never deletes its files; one that was never saved is deleted at the next start | It can be put back until then |
| 26 Dec 2026 | API keys are possible, kept in the computer's key store with `keyring`, and never used unless somebody picks them | Not everybody has a subscription. A key costs money for each paper, so `auto` never takes one |
| 26 Dec 2026, replaced the same day | The page of the app was drawn anew: the drop area is a printed page that says what leaves the computer, finished papers show which places to look at, and three questions for the AI can be copied | People stopped at a finished file and did not know what to do with it |
| 26 Dec 2026 | **Three jobs decide what is worth doing: analysing many papers, reviewing one, writing with sources.** Checking tables is a means | The work had drifted to table benchmarks. The check itself is not new either: quotable does much the same |
| 26 Dec 2026 | The list of papers is called `00-START-HERE.md` and begins with a guide for the AI, then one line for each paper, then the abstracts. It replaces `papers.md` | In 165 questions the AIs opened the old list 22 times: they list the folder first and look at the first 100 names. The guide's own words are fixed, and what is copied from papers is called data, because a paper can hold instructions |
| 26 Dec 2026, replaced the same day | The page in the browser saves all papers in one folder, with that list | Before, only the command line made the list, and people with many papers use the page too |
| 26 Dec 2026 | Printed page numbers may have six digits (112827) or an article number before them (15:8), and are looked for in the first and last line of a page with wide white borders | In the writing test 6 of 7 wrong pages came from these three gaps. In 227 papers numbers were only added, none lost |
| 26 Dec 2026 | One question about many cells of a table is written once below it | It stood there up to 20 times |
| 26 Dec 2026 | On scans the AI marks what it is not sure of with [?]; there is no second reader | A second AI marked up to five right numbers for each wrong one and costs a second reading. The mark costs nothing: wrong numbers without one fell from 50 to 10 on 32 bad pages |
| 26 Dec 2026 | A scanned title page keeps its journal line | Without it a paper cannot be cited. It costs 11 header tests of the benchmark, 6 of them on a newspaper clipping |
| 26 Dec 2026 | A caption that is a picture is read by itself | It was dropped without a word because the table or figure had claimed it |
| 24 Dec 2026 | We do not compete on speed or on working without an AI account | MinerU and Marker are ahead there and have another goal; ours is right tables and figures for research |
| 24 Dec 2026 | **In a table the AI's spelling stays, unless the PDF's words say something else**: another letter, digit, gap or dash, or a power the AI wrote flat. Before, the PDF's characters replaced the AI's wherever both agreed | Of 309 cells changed in 227 papers, 1 was better than the AI's own, and some were worse ("yr⁻¹" to "yr−1") |
| 24 Dec 2026 | A bar drawn over letters is written "r̄" or "overline(…)", and named under the table | A PDF holds the bar as a line, not as text; without it a mean reads like a single value. It was the only wrong table of the second test |
| 24 Dec 2026 | **What the printed words prove is a fault; what only looks odd is a hint.** Of a fault the file warns. A hint is asked about once, then the AI's answer stands, and the file says "Looked at twice" | All 28 doubts in 281 tables were false alarms: the check had been stricter than it could prove. Counting faults and hints apart brought them down to 4, with 1.1% of planted errors missed |
| 24 Dec 2026 | Running heads are found by repeating at the edge of the page, and every line taken out is listed in `report.json` | Learned from Marker, which drops such lines by the look of a single page. Plain text only goes if it is the outermost line and repeats |
| 24 Dec 2026 | A table that goes on over the page stays in pieces; each piece names the columns it continues, unless it has names of its own | Joining would hide on which page a row is printed |
| 24 Dec 2026 | One sentence per line | A search in the file then finds the sentence, not a paragraph of 20 |
| 24 Dec 2026 | The journal's name, volume and pages stay on the first page, though the benchmark counts them as clutter | An AI needs them to cite the paper |
| 24 Dec 2026 | Nothing of MinerU's or Marker's code is used, only ideas, and never output of Marker's models | MinerU's licence has extra terms; Marker's models may not be used for a competing product |
| 23 Dec 2026 | All tables are plain Markdown, with merged cells repeated; this replaces the two rules on HTML tables below | HTML took 28% more characters for the tables with merged cells, JSON 4% more, and answers were no better. A repeated label makes each row, and so each search hit, understandable alone |
| 23 Dec 2026 | Stars and "<" in tables are written as printed | "0.039\\*\\*\\*" and "&amp;lt; .05" could not be found by searching for what the page shows. In a bold cell stars are still marked: `**0.52***` would look like three |
| 23 Dec 2026 | Page marks carry the printed page number | A citation needs page 2121 of the journal, not page 5 of the PDF. The label is kept whole (D412, S1, 25,181), and nothing is claimed where a page shows another one |
| 23 Dec 2026 | One list (`papers.md`, since 26 Dec `00-START-HERE.md`) for all papers of a folder, copied from them and not written by an AI | With 50 papers an AI must choose which to open; what cannot be found is left out |
| 23 Dec 2026 | Every symbol the PDF cannot name needs a sign of its own in the AI's reading | One sign could stand for two, or for none: "(0.04" passed for "(−0.04" |
| 23 Dec 2026 | The file stays Markdown | The same papers took 6% more tokens as JSON and 11% more as HTML, and were not answered better |
| 23 Dec 2026 | A list of contents with line and page at the top of the file | An AI that can open parts of a file need not read all of it. It saves 7 to 15% in Claude Code, less than hoped |
| 23 Dec 2026 | Cells must stand in the order of the page, compared pair by pair | In tables of one row or one column no other cell shows that two were swapped; 37 such planted errors had passed |
| 23 Dec 2026 | A letter that does not look like itself is not believed: a flat one is a dash, one that hangs below the line has a tail | Font names differ from publisher to publisher, shapes do not |
| 23 Dec 2026 | Broken web addresses are mended with the address the PDF keeps behind them, never replaced by it | A link can lead elsewhere than the printed words say |
| 23 Dec 2026 | A rule must help, or leave alone, at least three documents; the legend rule was removed | It helped 1 of about 530 documents |
| 23 Dec 2026 | Sonnet 5.6 at low effort is the recommended Claude model, Haiku 5.5 the cheap choice | Equal on tables; Haiku misread one figure, so the difference rests on little |
| 23 Dec 2026 | Edges that cut text off are moved to page coordinates before they are used; sideways tables are turned before the check | Visible values were lost and right tables refused in the final run |
| 23 Dec 2026 | **When the AI and the PDF's own text disagree, neither wins in silence.** Looks (an accent, a typed line, a script the PDF stores badly) are taken from the AI and named; a different digit, sign or letter is asked again, then both readings are shown | In 212 tables our program had overruled the AI in 36 cells and was wrong in all 36, once with a wrong number: the page prints "22", the PDF stores "12" |
| 23 Dec 2026 | A table with more than 10% of its words in doubt is shown with the printed text below it; only above 50% is it dropped | Right tables had been thrown away because the PDF's own text was damaged |
| 23 Dec 2026, replaced the same day | A heading over the whole table makes it HTML | In Markdown it stood over the first column only, though every AI had read it right |
| 23 Dec 2026 | A detailed log (`--log`, or a tick on the page), off normally. Normal runs keep the short `report.json` | It writes every question, answer, check and change with time and line of code. Because answers are kept, a paper that came out wrong can be run again with the log on, and the same run comes back at no cost |
| 23 Dec 2026 | Signed out, not installed, no model: shown with the next step before the first paper, not as an error in the middle of it | We start the app's own sign-in, never see a password, and install nothing |
| 23 Dec 2026 | The list of models is asked from the app; the file names the model that answered | A new model appears without an update of ours. "sonnet" in the Claude app meant 5.5 while 5.6 existed, so only the answer itself tells |
| 23 Dec 2026 | An answer for which Antigravity opened any file but the picture is thrown away | It can open every file on the computer and has no setting against it |
| 23 Dec 2026 | Letters of symbol fonts are never believed: a fixed table for fonts that keep one alphabet, the AI for the rest | In 16 of 17 PDFs with such fonts the stored letter was wrong: "lg" for "μg", "c²" for "χ²", "2" for a minus. One table for all is not possible: bullet fonts store "●" as "l" in one paper and as "A" in another |
| 23 Dec 2026 | Letters that are drawn but have no name in the PDF are marked unknown and read by the AI | PDFium leaves them out without a word, and with them the variables of some Word files |
| 23 Dec 2026 | An unknown symbol is only ever filled in, never removed, and never becomes a digit of a number | "r = �0.47" had become "r = 0.47": a lost minus sign |
| 23 Dec 2026 | The AI that reads a figure is told the title, the abstract and the sentences about the figure; without an abstract, the first long paragraph | Fewer wrong statements (8 instead of 14 in 52 figures) and no change in values. It is told to follow the picture: given false background on purpose, it never repeated it |
| 23 Dec 2026, corrected 24 Dec | A table column that seems to hide two printed columns is asked about again; what the AI then keeps is named under the table | A small local model merged two columns and the check let it pass. Columns printed very close together can still pass (README, "Limits") |
| 23 Dec 2026 | Antigravity (Gemini) is tried first, then Claude, then Codex | It is the one all scores were measured with |
| 23 Dec 2026 | The layout model runs on the processor, not the graphics chip | On an Apple laptop the graphics chip was slower (0.20 s against 0.17 s a page), and the neural chip gave other regions |
| 23 Dec 2026 | A server on the same computer gets two requests at a time | With twelve, most waited in its queue until they timed out |
| 23 Dec 2026 | Text nobody can see on the page is left out and reported | Papers have been found with hidden orders to AI reviewers; the reader's chatbot would obey words the reader never saw |
| 23 Dec 2026 | Words of a paper cannot act as HTML or load a picture | An image address in a PDF could tell its author when the file is opened |
| 23 Dec 2026 | A formula is "matching", never "verified" | The PDF's text holds a formula's symbols but not how they are arranged |
| 23 Dec 2026 | Every passage an AI wrote is marked in the file itself, not only in the report | The file travels without its report |
| 23 Dec 2026 | The local page has a secret address | Any program or person on the same computer could read the papers |
| 23 Dec 2026 | An AI's answer that is an excuse ("I cannot transcribe...") is treated as a refusal, and a transcription much shorter than the readable text stored in the PDF is not used | One such sentence had been accepted as the text of a page |
| 24 Dec 2026 | Where the AI sees more than the PDF stores (bars, script letters, the reach of a root, a fraction's line, a raised minus), the AI's reading stays and is named under the table | On 60 new papers the check had spoiled 5 tables that the AI had read right |
| 24 Dec 2026 | A table takes in rows right below or above that stand in its columns and belong to nothing else | The layout model cut off rows of tables; they ended up as loose text |
| 23 Dec 2026 | A cell with a symbol the PDF cannot name must match in every other character | A minus sign or digit changed by the AI beside a nameless "±" was called verified |
| 23 Dec 2026 | Panels, legends and titles that touch a captioned figure are read together with it | Read one by one, the legend of a chart belonged to none of its panels |
| 23 Dec 2026, replaced the same day | Tables are Markdown when simple and HTML when cells span rows or columns | Markdown cannot say which header covers which columns |
| 23 Dec 2026 | Every AI answer about a table is compared with the positions of the printed words, cell by cell | Similarity scores do not notice a lost minus sign |
| 23 Dec 2026 | One layout model instead of hand-written rules for columns, captions and figures | The rules had been tuned on a few papers |
| 23 Dec 2026 | PDFium reads the text; PyMuPDF and its layout package are gone | It reordered lines and joined table rows; its licence does not allow free use by everyone |
| 23 Dec 2026 | The local OCR models (Unlimited-OCR, Surya, Qwen) are gone | 20 to 190 seconds per page, and less accurate |
| 23 Dec 2026 | A new program beside an untouched copy of the old one | 2,900 lines in one file and 45 scripts, with repairs on top of repairs |

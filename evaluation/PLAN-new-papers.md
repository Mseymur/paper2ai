# Plan: tables of papers nobody here has seen

Written on 24 December 2026, before the first paper was downloaded. Changes after that are listed at the end, with their reason.

**Question.** How many tables of new papers from many fields come out right with our program, with MinerU, Marker and MarkItDown, and
when an AI is simply given the PDF?

**Why again.** The benchmark pages and the 107 library papers were all seen while the program was built. Our program is frozen before
this test (folder and fingerprint: end of this file). What it gets wrong here is counted, also if it is repaired later.

**Papers.** arXiv, because the authors' own LaTeX source says what stands in each table: a truth that neither we nor an AI wrote.
15 fields: astro-ph.GA, cond-mat.mtrl-sci, hep-ex, physics.med-ph, physics.ao-ph, quant-ph, q-bio.QM, q-fin.ST, econ.GN, stat.AP, math.NA,
eess.SP, cs.CL, cs.HC, cs.CV. In each, the two newest papers handed in up to 22 December 2026 that have the field as their first one,
2 to 40 pages, and LaTeX source with at least one table of 3 rows and 2 columns or more. Two tables of each paper, drawn with a fixed seed.
Nobody looks at a paper before all programs have run. A paper is left out only if a file cannot be downloaded or opened; it is listed.

**Programs.** Ours with Claude Sonnet 5.6 (low) and with Claude Haiku 5.5 (low); MinerU 4.4.6 `standard`; Marker 2.2.1 as it runs by default on this
Mac; MarkItDown 0.1.10; Claude Sonnet 5.6 (low) with the PDF, asked for the table by its caption. One run each. A program that fails on a
paper has its tables counted as wrong, and is also reported without them.

**Judging.** By meaning, not by the letter. An AI (Claude Opus 5.6) gets the LaTeX of the table, a picture of the printed page, and the part of
one program's file that holds the table. It is not told which program. It lists every cell whose value is wrong, missing, or
in another row or column than printed; layout, bold, spacing and ways of writing do not count. Then:
- every table with an error is looked at by eye, against the picture, for all programs alike;
- 20 tables with a planted mistake and 20 without are mixed in, to know how often the judge itself is wrong.

**Measures.** Main: share of tables without any wrong, missing or misplaced value. Also: share of cells wrong, tables that are wrong **without a warning**,
seconds and dollars a paper, and lines of the page that are not in the file (`completeness.py`, no AI).
Difference between programs: drawing whole papers again 10,000 times (95%), exact McNemar test for ours against each, corrected after Holm.

**What would count against us.** A lead over MinerU, Marker or the plain PDF whose interval includes 0 is reported as "no difference shown".

**Limits known beforehand.** Only LaTeX papers with digital text, no scans; the judge comes from the same company as our reader; one computer.


## Changes, 24 December 2026, 01:40

Made after a review of this plan by an agent, before any program had run on a paper and before anyone had opened one.

1. **More papers and tables.** Four papers a field and up to four tables a paper, by the same rule, instead of two and two: 60 papers. The first
   draw (30 papers, 54 tables) would have shown a lead of 90% against 80% in only about 37 of 100 such studies. It is thrown away unopened; its
   papers come back, since the rule is the same.
2. **Two main comparisons**, named beforehand: ours with Sonnet against MinerU, and against Marker. All others are secondary. The interval from drawing whole
   papers again decides, because two tables of one paper are not independent.
3. **LaTeX read better:** also `deluxetable` and `wraptable`, commands from the authors' style files and over several lines, switched-off passages
   removed, and the longest document of a source is the paper. Where LaTeX and page differ, the page wins for all programs. A table that is not printed
   is dropped for all and listed.
4. **One rule cuts out the table for all programs:** a script takes the table (or, where a program wrote none, the lines) that shares most
   numbers and words with the LaTeX, from anywhere in the file, and turns it into the same bare grid: no notes, no marks, no names.
   Nothing found is looked up by eye and then counts as wrong.
5. **The judge** sees one table's versions from all programs in one question, as versions A, B, C … in a drawn order, with the page picture and the LaTeX.
   Planted and clean versions stand among them.
6. **By eye:** every table called wrong, and 10 of each program called right, without the program's name; the verdict is written before the name is shown.
7. **Warnings:** beside "wrong without a warning" also "right, but with a warning".
8. **A second score without any AI:** a row counts as right when all numbers of a LaTeX row stand in one row of the output, in order, with nothing else.
9. Not run, and said beside the result: MinerU `advanced`, Marker `balanced` and `vllm`, which need other hardware.

## Frozen

24 December 2026, 02:52: program, scoring scripts and list of tables copied to `frozen/2026-12-24-new-papers` (not published); fingerprint of the list of fingerprints: `7c6a33728a1db3a9…`.
Until then no output for these papers had been opened by a person or an AI, and our own program had not run on them. MarkItDown, Marker and MinerU had run (60 of 60 papers each).

## Changes, 24 December 2026, 03:00

After a second review, still before any output for these papers was opened. The program stays frozen; only the scoring scripts change, and are frozen again.

1. **A rehearsal** of the whole chain on a few older papers that the rule cannot pick. The scoring scripts are repaired there, not on the test.
2. **Controls for the judge** in questions of their own: 20 tables with one planted digit and 20 without, each shown alone. Beside its source, a changed digit could be found
   by comparing versions instead of looking at the page.
3. **Tables that our own parser cannot read** are counted for each program. A program does not lose a table because our parser is strict.
4. **Usage limits are not failures.** If the AI service refuses because of a limit, the paper is converted again. Every other failure counts as wrong.
5. **What counts as a warning:** "Doubtful", "Missing" and "failed" notes at the table. "Looked at twice, and left as the AI read it" is no warning; it is counted apart.
6. **The AI with the plain PDF** gets the caption and the table's heading row, not its values, and its answer to one table is never used for another.
7. **By eye:** a fresh agent that did not build the program gets a sheet without names and with letters in a drawn order; the names are joined after its verdicts are saved.
8. **Tables over two pages:** the judge sees both pages.
9. **"Unchecked: this table is a picture"** is a warning too, because it says that nothing confirmed the table.
10. **By eye:** every table called wrong of ours, the plain PDF, MinerU and Marker, 20 of MarkItDown (it writes few tables at all), and 10 called right of each program.

## Changes, 24 December 2026, 03:20, from the rehearsal on 8 older papers (20 tables)

Still before any output for the 60 papers was opened. What the rehearsal showed:

1. The search for a table also counted the words of its caption, and commands in which authors keep their numbers were not filled in. Four of 20 tables came
   out as "not found" for every program, which had made our lead look much larger than it is. Repaired: only the grid counts, with the commands filled in.
2. **Right means: nothing that would mislead** somebody who reads only this version (a wrong or missing value, or one in the wrong row or column). An empty cell for a printed dash, for
   example, does not count. "Without any difference" is reported beside it.
3. The score without AI now knows powers, citations and commands from the source.

Frozen again on 24 December 2026, 03:09, scoring scripts in `frozen/2026-12-24-new-papers/evaluation-2` (not published), program and list of tables unchanged, fingerprint `e4a5f60f341b6570…`.
In the last rehearsal the judge saw 19 of 19 planted digits and gave 20 of 20 copies the same verdict.
Scores of the rehearsal, for the record: ours 20 of 20 (both models), plain PDF 20, MinerU 16, Marker 15, MarkItDown 5.

**Crash, 24 December 2026, 03:12.** `new_papers_convert.py` converted three papers at once in one process, and PDFium, which allows one thread only, crashed after 13 papers. The program itself (command line and page) converts one
paper after the other and is not affected. The 13 results were set aside unread and the papers converted again, now in three processes. The frozen program is unchanged.

**Dropped for all programs, decided by the script before any verdict:** 5 of 181 tables, four of 2612.37633v1 and one of 2612.36989v1. They *are* printed, but their LaTeX holds look-up commands or drawings instead of the
values, so there is no truth to compare with. 176 tables remain.

**24 Dec 2026, 04:55, before any score was looked at.** The look by eye showed three faults of the measuring script, none of ours or of another program: for three tables it showed the
judges the wrong page (long prose nearby uses the same words; now rare words and words standing close together count), it showed two pages at most, and it left off short pieces of tables that a program
had written in more than two parts. Repaired with tests; the page changed for 5 of 176 tables and what was cut out for 17 of 1,056 versions (all of them grew by rows of that very table, one lost a stray piece). The judge and
a fresh look by eye repeat these. "not printed" now drops a table only when the table is on no page, never because a program wrote another table in its place.

**24 Dec 2026, 05:00, still before any score was looked at.** One more fault of the cutting script: for a table that is one part of a long list it could take the whole list. Now a table whose rows match and that is not much
longer is preferred, for all programs. 6 more versions changed; they were judged again and looked at again in two further sheets (by eye 6 and 7).

**Known and not repaired in the first test, because its score was already known:** the sheets showed a line break inside a cell as a space. Only our files have such breaks (8 papers). It cost us one table (2612.37524v1#1).

## Result of the first test and a second one, 24 December 2026, 04:15

**First test, final** (`new-papers-60/report.txt`, not published; 176 tables): ours Sonnet 165 right (93.8%), ours Haiku 164, MinerU 151 (85.8%), Marker 90 (51.1%), MarkItDown 21 (11.9%), the PDF given to Sonnet, one table a question, 173 (98.3%).
These numbers stay as they are, whatever is repaired. All 11 wrong tables of ours with Sonnet were traced: in 5 the program had spoiled what the AI had read right (minus of a lower bound 2, raised minus of a name 2, bars over letters 1),
3 are roots written without brackets, 1 table was cut off too early by the layout model, 1 had two lines of a cell joined by the scoring script itself, 1 has its heading above the table instead of in it.

**Second test.** Written before its papers are downloaded. The repairs must be proven on papers that did not show the faults. Same rule, fields, number of papers and tables, programs, judge, look by eye, scores and comparisons, with papers handed in
up to 30 November 2026 (so none of the first test). The program is frozen again before anybody opens a paper. Scoring scripts as repaired on 24 December, 05:00, with one more change, made now and for all programs: line breaks in a cell are shown as " / " instead
of a space. Main question: do we still lead MinerU and Marker? Second question, named beforehand: does the plain PDF still do better than ours with the same AI (first test: only ours right 3, only the PDF 11)?
Whatever comes out is reported beside the first test, not instead of it.

**Drawn:** 60 papers, 173 tables; 42 papers or tables left out by the rule (`left_out.json`). None is in the first test. arXiv numbers papers when it announces them, so some carry a December number although they were handed in by 30 November.

**Frozen for the second test, 24 December 2026, 05:32:** program, scoring scripts and list of tables in `frozen/2026-12-24-second-test` (not published); fingerprint of the list of fingerprints `b41c34a0e68dacca…`. Until then no program had run on these papers
and nobody had opened one. An agent had reviewed the repairs before (8 holes found and closed). On known pages this version is not worse anywhere: benchmark replay the same tests as before, 60 papers 358 tables verified and 21 doubted (first test 342 and 37), library the same but for one table that got its lost rows back.

## Result of the second test, 24 December 2026

All six programs ran on 60 of 60 papers without an error. 224 verdicts were looked at by five blind agents.

**With the scripts as frozen** (`new-papers-nov/report-frozen-script.txt`, not published; 172 tables, 1 dropped): ours Sonnet 169 right (98.3%), ours Haiku 166, the PDF one table a question 169, MinerU 134 (77.9%), Marker 87, MarkItDown 32.

**Two faults of the measuring script, found afterwards, when the scores were known.** Both are corrected for all programs, and both numbers are reported:

1. It took `**` for bold print and removed the stars of "0.004**" and "10**(-8)" from what the judges were shown. Two blind agents noticed it. Now only paired marks are removed. The verdicts concerned were asked again and looked at again: 16 in the
   second test (11 right, 5 wrong), 4 in the first (3 right, 1 wrong).
2. One table of formulas (2611.41628v1#1) had been dropped as "not printed", because the script looked on the wrong page. It is printed. Now the caption decides when the words cannot. Judged blind: only the plain PDF has it right. Ours is **wrong**, so this
   correction counts against us.

**Final** (`report.txt`, 173 tables, none dropped): ours Sonnet **172 (99.4%)**, ours Haiku 169 (97.7%), the PDF 172 (99.4%), MinerU 136 (78.6%), Marker 87 (50.3%), MarkItDown 32 (18.5%).
The first test counted again with the same script: ours 166 (94.3%), 165, the PDF 173, MinerU 152, Marker 90, MarkItDown 20.

**The two questions named beforehand.** Do we still lead MinerU and Marker? Yes: 36 tables right only in ours and none only in MinerU's. Does the plain PDF still do better with the same AI? No: 172 and 172, each right once where the other is not. Without an AI judge it
still does (72.3% against 65.3% of tables). All 17 tables where another program was exact and ours not were looked at: only ways of writing differ, no value.

**The program changed again after this test** (see RESULTS.md, "what the second test led to"). The numbers above belong to the frozen version. The changes were tested on known papers only.

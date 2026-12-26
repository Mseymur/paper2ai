# Plan: does the converted library help somebody who writes?

Written on 26 December 2026, before any paragraph was made or question asked. Results go to [RESULTS.md](RESULTS.md).

**Why.** The library test ([PLAN-library.md](PLAN-library.md)) asked for one fact at a time. Somebody who writes with an AI hands over a whole paragraph and wants to know: is each
sentence true to the paper it cites, what must be corrected, and which page do I cite?

**Task.** 16 paragraphs of 5 sentences. Each sentence reports one finding of another paper of the same library of 107 papers, cited by authors and year. A coin drawn from the fact's name
decides which sentences are false: exactly one thing in them is changed. The facts come from the same evidence ledger, none of them was used in the library test, at most 3 from one paper. The AI returns for each sentence a
verdict (supported, contradicted, not found), the correction, and the page number printed in the paper. A new chat for each paragraph; the folder is all it gets.

**Arms.** The PDFs, our files (program of 26 December, `papers.md` included), Marker 2.2.1 `fast`, MarkItDown 0.1.10 (files of the library test). Haiku 5.5 low reads all four, Sonnet 5.6 low the first two, to save allowance. One run each, in random order, three at a time.

**Scores.** 1. Sentences with the right verdict, of 80 (main). 2. False sentences whose correction names what was changed, judged by Opus 5.6 without the arm's name; every answer called wrong is looked at. 3. Page: right when the number given is one that the
ledger names for that fact; only sentences count for which the ledger names a printed page. 4. Tokens, dollars and seconds a paragraph.

**Comparisons named beforehand:** ours against the PDFs for each model, score 1, exact McNemar test, corrected for the two (Holm). Everything else is described only. With 80 sentences a difference under about 10 points will not be seen; then we write "no difference shown".

**Limits known before.** One field, one library that the program was tried on, false sentences written by an AI, one company's app and models. The ledger was made with an AI's help and may name a wrong page.

## Changes, 26 December 2026, before the first question was asked

- **A further arm, `new`.** The records of the library test show that the AIs opened our list `papers.md` in only 22 of 165 questions: it stood behind all papers in the folder, and they look at the first 100 names. The list is now called `00-START-HERE.md`, says in five
  points how to search, cite and trust the files, and gives each paper one line before the abstracts. `new` is our folder with this file, `ours` the same papers with the old list. The change was made from the records of the library test; nobody had looked at the paragraphs.
- Main comparisons are therefore `new` against the PDFs, for each model. `new` against `ours` tells whether the change is worth keeping; it is described, not tested. Sonnet reads the PDFs and `new`.

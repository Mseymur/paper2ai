# Research log, 23 Dec 2026

What was read or measured before the rebuild, and what each finding changed. "Measured here" means run on the development Mac on that day.
"Reported" means the authors' own number, not reproduced.

## The problem, measured on our own output

The best stored October output (`--wave --fast`, Pini et al. 2023) still had silent errors that no scorer had flagged:

| Where | Output said | The PDF says |
|---|---|---|
| Pini et al. 2023, page 1, prose | "embedded in 2015; Bauer and the nutritional labels effectively (Ahn et al. Reisch 2019)" | "embedded in the nutritional labels effectively (Ahn et al. 2015; Bauer and Reisch 2019)" |
| Pini et al. 2023, Table 1, Product 3 | `Overall nutritional value: Cocoa butter Low` | `Cocoa butter` ends the ingredients list; the value is `Low` |
| Pini et al. 2023, Table 1, cereals | `Low in fat` listed as an *unhealthy* ingredient of Product 2 | It is the last *healthy* ingredient |

So the prose was not 100% right either. The PDF's own text is correct; the converter library reordered it.
Tables taken from the text layer were never checked; only tables read by a model were.

## Tools and models

| Finding | Source | Consequence |
|---|---|---|
| PyMuPDF is AGPL-3.0 or commercial. The installed `pymupdf-layout` 1.28 is "Polyform Noncommercial or Artifex Commercial" (its own METADATA). | [PyPI](https://pypi.org/project/PyMuPDF/), installed package | A public tool that anyone can use needs another PDF library |
| pypdfium2 (Google's PDFium) is Apache/BSD. Per-character boxes, font names, rotation and hyphen flags are available through its raw API. Measured here. | [PyPI](https://pypi.org/project/pypdfium2/) | Used for all text |
| PP-DocLayoutV4 (Apache-2.0, 137 MB ONNX, no PyTorch) labels tables, charts, images, captions, notes, headers, footers and formulas and predicts reading order. Measured here: 0.14-0.18 s per page on CPU. | [Model](https://huggingface.co/PaddlePaddle/PP-DocLayoutV4_onnx) | Replaces the hand-tuned figure, caption and column rules |
| Surya's weights are restricted (modified OpenRAIL-M) | [Repo](https://github.com/datalab-to/surya) | Not used |
| Codex CLI (`gpt-6-luna`) read a labelled figure correctly in 6-9 s. Measured here, one figure. | this machine | Vision model through the user's own CLI account is fast enough |

## Papers

| Finding | Source | Consequence |
|---|---|---|
| Answering from parsed Markdown beat answering from the PDF in 4 of 6 model pairs, and cost 1.6-18.1 times less per answer (reported; 19 questions). The figure step was 73.5% of the time. | [CLEAR, 2611.38876](https://arxiv.org/abs/2611.38876) | The product idea holds. Figures decide the speed, so they must run in parallel |
| Same paper: a 4B local model failed completely on 9 of 30 tables at its first token limit | same | Small local models are not trusted alone with tables |
| Several parsers describe charts without extracting the data; chart scores range from 1.2 to 92.6 (reported; written by the vendor whose product leads) | [ParseBench-2, 2611.17400](https://arxiv.org/abs/2611.17400) | Ask for the data table of a chart, not a description |
| Similarity scores hide serious errors: an invented table scored 98.6 | same | Score exact cells, never similarity |
| Re-reading only flagged regions and keeping the original when the check fails gave +3.8 overall; whole-page model output did not beat the parser (reported) | [ParseFixer, 2606.11977](https://arxiv.org/abs/2606.11977) | Check first, retry only what fails |
| No clear winner between Markdown and HTML tables; results differ by model and dataset | web survey, abstracts only | At first HTML where cells span rows or columns. Since 23 Dec 2026 always Markdown, with merged cells repeated: measured, HTML took 28% more characters (see `evaluation/RESULTS.md`) |

Not read: `inscriber`, the closest existing project (its page blocked automated reading).

## Reading log

Written on 23 Dec 2026. The reading log says how far each source was read. "Agent" means a helper read the text and
reported; the numbers cited then rest on its report. Read a source yourself before you cite a number from it.

| Source | Read |
|---|---|
| CLEAR, [2611.38876](https://arxiv.org/abs/2611.38876), 9 pages | in full |
| OfficeQA Pro, [2603.08655](https://arxiv.org/abs/2603.08655), 24 pages | in full |
| Long-document QA, [2609.29933](https://arxiv.org/abs/2609.29933), 24 pages | in full. The agent had skipped a part in the middle |
| SciVer, [2506.15569](https://arxiv.org/abs/2506.15569); SciClaimEval, [2602.07621](https://arxiv.org/abs/2602.07621) | agent |
| ParseBench-2, [2611.17400](https://arxiv.org/abs/2611.17400); ParseFixer, [2606.11977](https://arxiv.org/abs/2606.11977) | agent, in parts: not proven complete |
| Numerical evidence extraction, [KONVENS 2026](https://www.korpuslab.uni-hamburg.de/en/konvens2026/125.pdf) | extracts only; the agent could not open it |

## Newer versions of the parts, checked 23 Dec 2026

| Part | Used by | Installed | Newest | What follows |
|---|---|---|---|---|
| PyMuPDF, PyMuPDF4LLM, its layout model | old program only | 1.28.0 | 2.3 (18 Dec 2026) | Still AGPL or commercial, so not for a free program; can be compared with |
| Transformers | old program only | 4.57.1 | 5.27.1 | The new program runs no such model |
| Everything the new program needs | new program | newest | newest | Nothing to do |
| MarkItDown | neither; older `.md` files and our comparison | 0.1.10 | 0.1.10 (3 Dec 2026) | Same output as 80 of 81 of those files, so a newer version does not repair them |

## From an earlier project

Adopted: the reading rule is fixed before a run; outside authors write the test answers; generated data is called generated;
one scoreboard; one small entry page; old work is kept, not deleted.

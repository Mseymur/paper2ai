# Plan of the second study: where errors arise, and which AI to recommend

Written 23 Dec 2026, before any of its measurements. Changes are dated at the end, before the run they affect.

## Questions

1. Of the errors left, how many does the AI make, how many does our own program make afterwards, and how many are not errors but
   the benchmark's way of asking?
2. Which model and effort reads tables best for its price?
3. How good is the whole program on pages it has never met?
4. Does an AI answer better from our file than from the PDF itself? So far this was only tested against plain text.

## Why the scores looked confusing

One run gave two numbers for tables, 88.6% and 94.3%. No AI judged either of them. Both are Ai2's tests, which look for an exact
string and its neighbours. The second ignores spaces, punctuation and capitals. Neither says how many *statements* in the file are
true. This study therefore names three measures and always says which one it uses:

| Measure | Question | Who decides |
|---|---|---|
| **Official** | Does the file pass Ai2's test as written? | Ai2's code. Only this one may be compared with other tools |
| **Content** | The same, ignoring how it is written | Ai2's code after `--content` |
| **True** | Does the file say what the page shows? | Each failed test, and a sample of passed ones, judged against the picture of the page |

## The pages

| Set | Pages | Use |
|---|---|---|
| Known: dev and held-out halves | 240 | Question 1. Both were looked at, so they prove nothing new |
| Models: fresh table pages, chosen by hash | 40 | Question 2. Not used to judge the whole program |
| Final: all other fresh table pages, and 40 + 30 fresh column and header pages by hash | 48 + 70 | Questions 3 and 4. Opened once, after the code is frozen |

## Question 1: follow each failed test through the program

For every test of the known tables, the same question is asked after each step, replayed from kept answers without a new request
(`trace_errors.py`):

| Step | What it holds |
|---|---|
| 1. found | the table regions of the page: is there one at all? |
| 2. first answer | what the AI wrote, untouched |
| 3. chosen | first or second answer, with the PDF's own characters put in |
| 4. kept or demoted | the table, or its plain printed text when too much disagreed |
| 5. file | the finished file |

The first step at which a passing test starts to fail names the culprit. "AI passes, file fails" means **we ruined it**; every such
case is looked at and explained. "AI fails, file passes" means we repaired it. Where all fail, the page decides between the AI,
a missed region, and the benchmark.

Reading order uses no AI, so its failures are followed another way: is the sentence in the PDF's text, is it in a region, did
the filter for headers and footers drop it, or does it only stand in another order?

A repair must have a cause that can be named, help or leave alone at least three documents, and lose nothing on the known sets.
No repair may use the wording of a benchmark test.

## Question 2: models

- **Same work for all**: the same cut-out pictures, prompt, words and checks. Only model and effort change.
- **Candidates**: Gemini Helium (low, medium), Hydrogen (low), Neon (low), Carbon (low); Claude Haiku 5.5, Sonnet 5.6, Opus 5.6 (low),
  and Sonnet 5.6 (medium). OpenAI's are left out: their usage limit is reached.
- **Pilot first**: five pages per price class, with the usage read before and after. It decides how many candidates are affordable.
- **Two rounds**: all candidates on 20 pages, then the best on all 40. The best two are run twice with separate caches, so the
  second run is a real one; the difference is the noise.
- **Compared page by page**, with a 90% interval from resampling pages (tests on one page are not independent). "Clearly beaten"
  means the whole interval of the difference is below zero.
- **With and without help**: the best model also reads the pictures without the PDF's words, to see what our program adds.
- **Kinds of table**: simple; merged headers; dense (over 200 words). There are only about four scans, too few for a conclusion.
- **Measured per candidate**: tests passed by the raw answer and by the finished file; words that disagree with the PDF per
  thousand; tables verified at first try; refusals; seconds; tokens; price at the public list price, thinking included.
- **The recommendation**: the cheapest candidate that is not clearly beaten by the best one. A candidate whose wrong value was
  called verified is out until the check is repaired.
- **Price** is tokens at the public list price. Through the apps every request carries about 11,000 tokens of the app's own
  instructions, so it is no forecast of an API bill.

## Question 3: the final run

Code frozen first, then one run. Targets, set before it:

| | Target |
|---|---|
| Tables, true measure | at least 95% |
| Wrong value in a table marked "verified" | none |
| Tables, official and content | no target: other pages than before, so shown with an interval |

**The true measure**, fixed now: let *p* be the share of tests passed by content, *f* the share of 40 sampled passes that judges
find false, and *c* the share of failures in which they find the file right. True = p(1 - f) + (1 - p)c.

**Judges**: two AIs from different companies see the picture of the page, the claim and our file, not the benchmark's verdict nor
each other. A third look decides where they differ, and the case is listed. **They are tested first** on cases with known
answers, half of them with a planted wrong cell; how often each misses one, or raises a false alarm, is reported. Every failed
test inside a "verified" table is also looked at by hand, because that is where a wrong verified value would show.

Judges examine; they never steer the code. Their scores are known to be poor signals for tuning
([study](https://arxiv.org/abs/2607.13347)), while as final examiners they agree with people better than string measures do
([study](https://arxiv.org/html/2603.18652v1)).

If a target is missed, that is the result. The code is not changed and re-run on the same pages.

## Question 4: our file against the PDF itself

This needs whole papers with figures that the program has never met. Fetching them needs a decision first. Until then only a
narrower version is possible, and is called that:

- **The 48 earlier questions** on four whole papers the program was built on.
- **Three ways of handing over the paper** to the same model: the PDF, our file, the plain text. Nothing else differs. The PDF is
  opened by the company's command-line app, which is not the same as an upload in a chat window; the route is named.
- Two models from two companies answer. Answers are compared by meaning, without knowing where they came from.

## Question 5: does the program add anything to normal use of a chatbot?

Written on 23 Dec 2026, before any run. Question 4 could not answer this: its questions were easy (47 of 48 right from the PDF), its
papers were known to the program, and Claude Code looked at the pages in a way a chat window may not. Its 48 questions have since led to
a repair and to a recommendation, so they are practice material from now on and prove nothing.

**Normal use** is a file dropped into the chat window of a product people pay for. The companies' help pages say when the pages are not
looked at (read on 23 Dec 2026; to be tested with one picture question each, because such pages change):

| Product | Pages looked at | Only the text |
|---|---|---|
| [Claude](https://support.claude.com/en/articles/8241126-upload-files-to-claude) | PDF of up to 100 pages in a chat | 101 to 1,000 pages; most files in classic projects |
| [ChatGPT](https://help.openai.com/en/articles/8555545-file-uploads-faq) | PDF in a chat | project files and GPT knowledge may lose their pictures |
| [Gemini](https://support.google.com/gemini/answer/14903178) | the page does not say | the page does not say |

**Five situations, each with its own expectation and its own verdict.** They are what people do, chosen before any result:

| | Situation | Expected |
|---|---|---|
| A | One paper of under 60 pages in a chat | a draw |
| B | One document of over 100 pages | ours better on figures and tables |
| C | Papers as files of a project | ours better on figures |
| D | Eight papers in one chat, questions that need several of them | open |
| E | One paper, a cheap model | ours slightly better |

- **Two arms**, same product, model, question and wording: the PDF, or our file. Each chat is new, with memory switched off.
- **Papers**: eight unseen ones for A, C, D and E, two of over 100 pages for B. They are drawn by a rule, not picked: the first paper of
  its field on arXiv since 15 Nov 2026 with a CC BY licence, at least 3 figures and 3 tables, and 12 to 60 pages. The eight fields
  are fixed: neuroscience, economics, human-computer interaction, medical physics, materials, statistics, astronomy, language.
  They are newer than the models' knowledge, so nothing can be answered from memory.
- **Questions**: 12 per paper, 24 per long document, 16 across papers: 160. A third each on tables, on figures, and on text, formulas
  or footnotes. A third ask for a whole row, column or series, because that is what people need for a review. Opus 5.6 writes them from the pictures of the pages
  only, before any arm runs; it neither converts nor answers. 40 of the answers are checked against the page by hand; if more than
  2 are wrong, all are checked.
- **Score**: an answer is right when every value asked for is right. Wrong and "not found" are counted apart, because a wrong value that sounds
  sure does more harm.
- **Decision rule**: the arms are compared question by question. "Better" is said only when an exact two-sided test on the questions where
  the arms differ gives less than 5%, corrected for five situations (Holm). Otherwise the verdict is "no difference shown".
- **Cost and time of both arms are reported**, the conversion included.
- The converter is frozen before the papers are fetched and is not changed because of them. Every situation is reported, whatever it shows.
- Fetching the ten papers and using the chat windows both need a decision first. The pilot runs on known papers and only tests the
  tools.

## Limits kept during the study

- Usage caps: Gemini is stopped at 25% left in the week, Claude inside Antigravity at 50%, and the Claude account by a
  cap in list-price dollars set from the pilot. No local model is run.
- A run that meets a usage limit is void. It is finished later, never scored half-read.
- Every run leaves a record: model, effort, fingerprint of the code, tests per page, tokens, seconds. Tables in RESULTS come from
  these records.
- Only published benchmark pages and test papers are sent, and only to the accounts used for this study.
- Every number goes into [RESULTS.md](RESULTS.md) with date, model and number of runs, the bad ones too.

## Changes to this plan

**23 Dec 2026, before the first model run**

- The program was changed after question 1 (when AI and PDF disagree, neither wins in silence), so question 2 uses the new version.
  Each record holds the fingerprint of the code.
- The Claude models run first, because Gemini's five-hour usage limit is reached until the evening. Cap for the Claude account:
  15 dollars at list price for the whole of question 2.
- Added measure: the program's detailed log of every page is kept beside its record, so each failed test can be followed.

**23 Dec 2026, after the pilot (5 pages, 4 Claude settings, all 33 of 34 tests), before the 20 pages were scored**

- The names `sonnet` and `opus` of the Claude app turned out to mean version 5.5, not 5.6. These runs are kept under their true
  version, and the planned 5.6 models are run as well, by their exact names.
- The pilot's first content score (23.5%) was wrong: the new script loaded the tests before switching to the content measure.
  `olmocr_bench.py` and `trace_errors.py` load them after it, so no earlier number is affected.
- Pilot prices per page: Haiku 5.5 0.4 cents, Sonnet 5.5 6 cents, Opus 5.5 11 cents. All candidates can afford 20 pages.

**23 Dec 2026, after 20 pages with 7 Claude settings, before the second round**

- All seven passed the same 125 of 130 tests (content), on answers that do differ. These tests cannot rank them, so two things are
  added: the share of words in the first answer that disagree with the PDF, and the "bare" run (the picture without the PDF's
  words) for three models instead of only the best. Bare is what a scan demands of an AI.
- Second round, 40 pages: Haiku 5.5 low and Sonnet 5.6 low, with help and bare; Opus 5.6 low bare on 20, to stay below the cap.
- One mistake of our own was found and repaired: a heading over the whole table lost its width in the file, though all seven AIs had
  it right. The known pages neither gained nor lost a test. All runs were repeated from kept answers with the new code.

**23 Dec 2026, after the first exam of question 4, before the second**

- First exam, 48 questions: Sonnet 5.6 answered 47 from the PDF and 47 from our file, Haiku 5.5 answered 44 and 46. **The hoped-for lead
  over the PDF is not there.** From plain text it was 27 and 29. This result is reported whatever the next runs show.
- The questions name the page of the PDF, which tells a reader of the PDF where to look. The exam is therefore repeated without page
  numbers, twice, for both models, with the PDF and with our file. The wording of the questions is otherwise the same, except the two
  that were *about* a page change.
- One figure description by Haiku was wrong (the tick stands on the second segment, not the first). The table study says nothing
  about figures, so the four papers are also converted with Sonnet 5.6, and later with Gemini, and the same exam is taken from each.
- Cap for question 4: 10 dollars at list price.
- Also learned: our program had refused right answers about nameless symbols when the AI had copied a sliver of the neighbouring line
  too. Repaired; none of the 240 known pages changed.

**23 Dec 2026, after the exam with files made by two figure readers, before the code is frozen**

- The legend of one figure stood outside our cut-out, so no AI could have named its colours: our mistake, not the AI's. Short labels
  beside a figure now belong to it. Of 245 known documents this changes that one page and no other.
- After that repair, the same 48 questions: from files made by Haiku 5.5, Sonnet 5.6 answered 46 and Haiku 47; from files made by
  Sonnet 5.6, both answered 48. The difference is one figure (the tick on the second segment) and one slip by a reader. Haiku made
  the same mistake at medium effort. That is a hint, not proof, that Haiku reads figures less well: these are 23 figures in four
  papers the program was built on.
- Price of the four papers at list price: Haiku low 0.15 dollars, Haiku medium 0.17, Sonnet 5.6 low 2.33.
- The program now recommends Sonnet 5.6 low and names Haiku low as the cheap choice. Gemini is still to be compared.
- **Corrected the same day:** it was decided that no repair be made for one situation. The legend repair acted in 1 of about 530
  documents, so it was taken out again.
- The final run, fixed now: 48 table pages (246 tests), 40 column pages and 30 header pages that no earlier run has touched.
  Reader: the recommended model. `judge_tables.py` draws the cases (all failed tests, 40 passed ones, 40 trial cases). The judges are
  Opus 5.6 and a Gemini model; neither is the reader.
- At most three processes at a time: twelve at once made the computer slow.

**23 Dec 2026, code frozen for the final run (fingerprint fe7024fc5958 of src/paper2ai/*.py)**

- Gemini on the same table pages: Helium low and medium, Hydrogen, Neon and Carbon low passed the same 125 of 130 tests as the seven Claude
  settings. On 40 pages Helium low passed 241 of 249 against 242, because it declined to read one scanned page.
- Exam from files made by Helium low and by Hydrogen low: 48 and 47, like Sonnet 5.6; Haiku's files 46 and 45.
- Reader of the final run: Sonnet 5.6 low, the recommended Claude model. Haiku 5.5 low runs as well, as the cheap choice. The verdict
  on the targets is taken from Sonnet's run alone.
- Judges: Opus 5.6 low and Gemini Hydrogen low.

**23 Dec 2026, result of the final run, before the judges**

- Tables by content: 223 of 246 (90.7%) with Sonnet 5.6, 221 of 246 (89.8%) with Haiku 5.5; official 220 and 219. Columns by content 143 of 150, headers 71 of 88.
  This is clearly lower than on the pages before (97%). The code is not changed because of it; the judges now see the cases as planned.

**23 Dec 2026, after the judges**

- Verdict on the target: between 95.1% (strict) and 98.0% (lenient) true, so 95% is just met, as an estimate; no wrong value found in a verified table. Details in RESULTS.md.
- The code is no longer frozen: two general faults were repaired (cut-off edges inside placed drawings, sideways tables). The 118 pages
  are studied pages from now on. Question 5 starts from a new freeze, after the weak points found by reading a whole file are decided.
- The long papers for question 5 were searched from 1 Sep 2026, not 15 Nov, because too few theses are newer.

## Question 6: from 8 to 10, as the AI that reads the file

Added after the file had been rated 8 out of 10. Weak points found by reading two whole files, counted before any repair (six real papers
and 358 benchmark pages):

| Weak point | Before | Repair, from the cause | Counts as repaired when |
|---|---|---|---|
| Web addresses broken over lines | 308 of 644 clickable addresses of six papers stand whole in our files | The PDF holds the full address behind the printed one: where both agree letter by letter, the spaces (and hyphens lost at a line end) are put right. Nothing that is not printed is added | over 95% of the clickable addresses that are printed stand whole, no other text changes |
| Plain letters written as raised ones | 108 in 18 files | Raised or lowered is judged by the line the letter stands on, not by the height of its font's box | under 5, and real superscripts stay (known pages: no score falls) |
| Page marks jump back | 12 times in 5 of 6 papers | What stands between the two halves of a paragraph on the first page goes before the paragraph | 0, or named |
| No list of contents | all | Headings, tables and figures with line and page, in the head of the file | every line number is right, in every paper |
| Hidden digits under a logo | 1 file | White letters with other letters printed over them are not seen | gone, nothing visible lost |

Checked by: a test that fails first; six papers and 240 known pages, old against new, every kind of change looked at; the exam once more for
its price (does an AI that can open parts of a file read less?). The 48 questions are practice material, so their score proves nothing new.
Reading two whole files again at the end, one of them not read before.

**Outcome, 23 Dec 2026** (numbers in [RESULTS.md](RESULTS.md)). Reached: addresses, list of contents, hidden digits, raised letters (11 to 2 in the six
papers). Not reached: page marks, 12 to 4, named there. The list of contents saves less reading than hoped.

- Added on the way: the same four papers in four formats, and the PDF against our file once more, on the 48 practice questions.
- Not done as planned: no paper was left that had not been read before and had all its AI answers kept, so the last reading was of known papers.
- A separate review of the code came last and found a fault that every measurement had missed. From now on it comes before the numbers
  are written down, and each fault it finds becomes a kind of planted error where that is possible.

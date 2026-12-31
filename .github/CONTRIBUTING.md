# Contributing

The goal decides what is worth doing: an AI should be able to analyse, review and write with a converted paper, and never be misled by it.

## Report a paper that comes out wrong

Open an issue with a link to the paper, the page, what the page shows and what the file says. Please do not attach copyrighted PDFs. If you can, convert the paper again with `--log`
and add the lines of `log.md` that concern the place.

## Set up

```bash
git clone https://github.com/Mseymur/paper2ai && cd paper2ai
python3 -m venv .venv && source .venv/bin/activate
pip install -e . pytest pytest-cov ruff
pytest && ruff check src tests evaluation
```

[AGENTS.md](../AGENTS.md) has the map of the code and the rules, for people and AI tools alike.

## What a change needs

- **It is general.** A rule must help, or leave alone, at least three different papers. Say how many papers you tried and what changed in them.
- **A test** that fails without it.
- **No silent errors.** A wrong value that looks right is worse than a gap that is named. Changes to the table check are tried with `evaluation/attack_checker.py`.
- **Numbers, good or bad**, go to [evaluation/RESULTS.md](../evaluation/RESULTS.md), with what was not checked.
- Taking a rule out is as welcome as adding one, if the numbers stay.

## Where help is most useful

- Trying it on Linux and Windows
- Papers from fields and publishers we did not test, and tests with real reviewers and students
- A small open model for academic papers ("What comes next" in the [README](../README.md#what-comes-next)). Its training data must not contain output of Claude, Gemini, Marker or Surya, whose terms forbid it

AI tools may help you write a contribution. Say so, and check the result yourself.

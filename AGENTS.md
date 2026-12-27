# Instructions

This repo contains experiments around audio meant to prove concepts that could become money-making products.

## Speed

Optimise for results in the shortest calendar time. Nothing is in production, so an occasional error matters
less than waiting.

Calendar time optimisation means reducing the human-in-the-loop time to a minimum.

- Find faults without a person wherever possible, and ask for one only for what nothing else can answer.
- Ship the smallest version that unblocks the next step, and merge without waiting.
- Before merging, run only the tests that touch the change. Do not run a full suite for a small change.
- Do steps that can be undone without asking first, and say what was done.
- Safety limits that protect people, such as how loud a speaker may play, are not traded for speed.

CI is off for now: don't wait for GitHub checks. The workflow is kept in `.github/workflows/tests.yml`;
`gh workflow enable tests.yml` turns it back on.

There is one directory each for each experiment, with a spec.md describing what the purpose of the app/product is and a way to get started building it.
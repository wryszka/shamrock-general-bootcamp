# Lab: move a legacy R pricing model to Databricks with AI assistance

A 75-minute hands-on lab. The pricing team's RStudio script (a motor frequency × severity GLM) has to run on
Databricks. Attendees use **Genie Code** to rebuild it in Python, then **prove it matches the R original**: the
relativities to 0.01%, the premiums to the cent. Runs on **Databricks Free Edition** (serverless, no R needed).

Synthetic data for a fictional insurer, Shamrock General. Illustrative only.

## What's in here

| Path | What |
|---|---|
| `legacy/motor_pricing_glm.R` | The "legacy" script, unchanged R (relevel'd base levels, exposure offset, Gamma severity with weights) |
| `data/` | The policy extract (30,000 policies) and 6 sample quotes |
| `reference/` | **What the R script actually produced**: run on R 4.4.0 on a classic Databricks cluster, not hand-typed |
| `10_setup.py` | Loads it all into governed tables and defines `check_relativities()` / `check_premiums()` |
| `11_lab_r_to_python.py` | **The attendee notebook**: steps, `prompt(n)` cells that print ready-to-paste Genie Code prompts with each person's table names, check cells |
| `ATTENDEE_GUIDE.md` | **Hand this to attendees**: links, setup clicks, the five steps, what to do when a check fails |
| `../solutions/lab_r_to_python_solution.py` | Facilitator answer (statsmodels + the SQL rating stretch). Passes all checks |

## Starting it (attendees, about 3 min)
1. Free Edition: **Workspace → Create → Git folder**, URL `https://github.com/wryszka/shamrock-general-bootcamp`.
2. Open `lab_r_migration/11_lab_r_to_python` and attach to **serverless**.
3. Run the two setup cells. Your tables land in `<your catalog>.shamrock_<your name>`.

## Running it (facilitator)
| Time | Step |
|---|---|
| 0:00 | 5-min framing: understand → translate → reconcile → govern. "The check is what makes it safe to switch." |
| 0:05 | Setup + step 1 (Genie Code explains the R script) |
| 0:15 | Step 2: frequency. **The two traps the checker catches:** alphabetical base levels (R used `relevel`) and a missing exposure offset. Each gets a targeted hint |
| 0:35 | Step 3: severity (Gamma, log link, claims only, `weights = claim_count` → `var_weights`) |
| 0:50 | Step 4: price the quotes (exposure = 1 → offset 0) |
| 1:00 | Step 5: save as governed tables, look at History + Lineage. Stretch for the fast ones |
| 1:10 | Two or three people show their result; wrap: "this loop, at scale, is your migration" |

If someone falls behind, let them copy one block from the solution and carry on. The point is the check, not the typing.
If Genie Code isn't available in someone's workspace, the same prompts work in the Assistant chat.

## Why the tolerance is 0.01% and not exact
R's `glm` and Python's statsmodels stop iterating at slightly different points (about 1e-6 apart on the Gamma model).
A rating engine uses 4-decimal relativities, so 0.01% is the honest bar. Frequency matches to about 1e-13, and
premiums are checked to the cent.

## Rebuilding the reference (only if the data changes)
Run `legacy/motor_pricing_glm.R` unchanged on a classic cluster in dedicated access mode (R doesn't run on
serverless), with the two CSVs in its working directory, and export the relativities as (factor, level, relativity).

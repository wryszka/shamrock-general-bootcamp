# Hands-on: move a legacy R pricing model to Databricks, with AI

**75 minutes · Databricks Free Edition · no installs**

You take a pricing team's RStudio script (a motor claims frequency × severity GLM), rebuild it in Python with
**Genie Code** (the AI assistant inside Databricks), and **prove your version gives the same answers as the R
original**. A check cell tells you after every step whether you match.

---

## The links you need

| What | Where |
|---|---|
| Free Edition sign-up / log-in | https://www.databricks.com/learn/free-edition |
| The lab repository (copy this) | `https://github.com/wryszka/shamrock-general-bootcamp` |
| The notebook you work in | `shamrock-general-bootcamp` → `lab_r_migration` → `11_lab_r_to_python` |

---

## Important: R and Free Edition

> **R does NOT run on Databricks Free Edition.** Free Edition is serverless-only, and serverless runs Python and SQL.
> ([Free Edition limitations](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations))
>
> **R DOES run on full Databricks** (your company workspace). It runs in notebooks on classic compute in
> dedicated access mode, and an existing script runs unchanged.
> ([R on Databricks](https://learn.microsoft.com/en-us/azure/databricks/sparkr/))
>
> So today you **read** the R script and **rebuild it in Python**. You don't run R. That's also the most common
> path when teams standardise.

---

## Setup (5 minutes)

**1. Log in to Free Edition.**
Go to https://www.databricks.com/learn/free-edition. Sign up with any email if you don't have an account yet.
It's free and needs no card.

**2. Copy the lab into your workspace.**
1. In the left bar, click **Workspace**.
2. Click **Home** (your own folder).
3. Top right, click **Create** → **Git folder**.
4. Paste into *Git repository URL*: `https://github.com/wryszka/shamrock-general-bootcamp`
5. Click **Create Git folder**.

**3. Open the notebook.**
`shamrock-general-bootcamp` → `lab_r_migration` → **`11_lab_r_to_python`**

**4. Connect to compute.**
Top right of the notebook: click **Connect** → choose **Serverless**.

**5. Run the two setup cells (section 0), one at a time.**
- Cell 1 installs `statsmodels`. The Python process restarts; that's normal.
- Cell 2 loads the data and the checkers. It takes about a minute.

✅ **You're ready when you see:** `Prompts ready: run prompt(1) ... prompt(5). Your tables are in workspace.shamrock_<your name>`

**Run a cell:** click inside it and press **Shift + Enter**. Don't use "Run all": the step cells are meant to run one by one.

**Open Genie Code:** click the Genie Code / assistant icon in the right-hand panel, or press **Cmd + I** (Mac) or
**Ctrl + I** (Windows) inside a cell.

---

## The five steps

Every step works the same way:

1. Run the **`prompt(n)`** cell. It prints a ready-made prompt that already contains *your* table names.
2. Copy it and paste it into **Genie Code**.
3. **Read the code it writes**, put it in the empty cell and run it.
4. Run the **check** cell: ✅ means you match R, ❌ comes with a hint.

| Step | What you do | Check | Time |
|---|---|---|---|
| 1 | Ask Genie Code to **explain** the R script | (read the answer) | 10 min |
| 2 | Rebuild the **frequency** model (Poisson GLM) | `check_relativities(freq_rel, "frequency")` | 20 min |
| 3 | Rebuild the **severity** model (Gamma GLM) | `check_relativities(sev_rel, "severity")` | 15 min |
| 4 | **Price** six sample quotes | `check_premiums(quotes)` | 10 min |
| 5 | **Save** the results as governed tables, then look at them in **Catalog** | (open the tables) | 5 min |

**What "matching R" means:** every relativity within 0.01% of R's, and every premium to the cent. The answers you're
checked against are what the R script really produced, run on full Databricks.

---

## If the check says ❌

| Hint you see | What to do |
|---|---|
| "Your base levels differ from R's" | R chose its own base levels with `relevel()`: age **36-50**, vehicle **B**, region **Rest of Ireland**, NCD **0**. Ask Genie Code to use exactly those as the reference levels |
| "The intercept is far off… exposure offset" | The model needs `offset = log(exposure)`, not exposure as a feature |
| "rows not found" | Name the columns `factor`, `level`, `relativity`, with factor names exactly as in the data (`age_band`, …) |
| Severity is off | Gamma family, log link, only rows with claims, weighted by `claim_count` (`var_weights`) |
| Premiums differ | Price **one year** of exposure: offset 0 |
| `NameError: freq_rel is not defined` | Your code cell hasn't run yet, or named the result differently |
| Something else is stuck | Put your hand up. Falling behind is fine; the point is the check, not the typing |

---

## Done early? Stretch tasks

1. **Rating in SQL:** ask Genie Code for a SQL query that prices `lab_sample_quotes` by joining your two
   relativity tables. Run `check_premiums()` on the result.
2. **Version the model:** log the frequency model with MLflow and register it in Unity Catalog.
3. **Break it on purpose:** drop the offset, or use alphabetical base levels, and watch the check catch it.

---

## What you just practised

**Understand → translate → reconcile → govern.** The AI writes most of the code; the check against the original's
answers is what makes it safe to switch. The same loop works for SQL Server procedures, SAS or spreadsheets, one
script at a time or a whole estate.

*Synthetic data for a fictional insurer, Shamrock General. Illustrative only.*

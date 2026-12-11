# Databricks notebook source
# MAGIC %md
# MAGIC # Lab · Move a legacy R pricing model to Databricks, with AI doing the heavy lifting
# MAGIC
# MAGIC **The situation.** The pricing team's motor model lives in an RStudio script: a frequency × severity GLM
# MAGIC that turns a policy extract into **relativities** and **risk premiums**. It has to run on Databricks. You'll
# MAGIC use **Genie Code** (the AI assistant in this notebook) to rebuild it in Python, then **prove it gives the same
# MAGIC answers as the R original**.
# MAGIC
# MAGIC **The pattern you'll practise:** *understand → translate → reconcile → govern.* The same four steps work for
# MAGIC SQL Server procedures, SAS or spreadsheets.
# MAGIC
# MAGIC | Step | You do | Time |
# MAGIC |---|---|---|
# MAGIC | 0 | Run the setup cells | 3 min |
# MAGIC | 1 | Ask Genie Code to explain the R script | 10 min |
# MAGIC | 2 | Translate the **frequency** model, then check it | 20 min |
# MAGIC | 3 | Translate the **severity** model, then check it | 15 min |
# MAGIC | 4 | Price the sample quotes, then check to the cent | 10 min |
# MAGIC | 5 | Save the result as a governed table | 5 min |
# MAGIC | ★ | Stretch: the same rating in SQL; log the model with MLflow | if time |
# MAGIC
# MAGIC **How to open Genie Code:** the assistant icon in the right-hand panel (or `Cmd/Ctrl + I` inside a cell).
# MAGIC The prompts below are suggestions; change them as you like. **Always read the code before you run it.**
# MAGIC
# MAGIC *Synthetic data for a fictional insurer, Shamrock General. Illustrative only.*

# COMMAND ----------

# MAGIC %md
# MAGIC ## 0 · Setup (run both cells)

# COMMAND ----------

# MAGIC %pip install statsmodels --quiet

# COMMAND ----------

# MAGIC %run ./10_setup

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1 · Understand: this is the script you've been handed
# MAGIC Run the cell to print it. Then ask Genie Code:
# MAGIC > *Explain the R script printed by the cell above to a pricing analyst: what each model is, the base levels, the offset and the weights.*

# COMMAND ----------

print(LEGACY_R)

# COMMAND ----------

# Your data is already a governed table (no more CSV extracts)
display(spark.table(f"{FQ}.lab_motor_policies").limit(10))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2 · Translate the frequency model
# MAGIC Suggested prompt (paste it into Genie Code):
# MAGIC > *Translate the frequency GLM from the R script above into Python with statsmodels. Read the table
# MAGIC > `{FQ}.lab_motor_policies` with spark and convert it to pandas. Keep the same base levels as the R `relevel()`
# MAGIC > calls, the Poisson family with log link and log(exposure) as an offset. Then build a pandas DataFrame
# MAGIC > `freq_rel` with columns `factor`, `level`, `relativity` (exp of each coefficient): one row per level of each
# MAGIC > factor, base levels with relativity 1, plus a row factor='(intercept)' for the intercept.*
# MAGIC
# MAGIC Tip: `print(FQ)` shows your table prefix, so use the real name in the prompt.

# COMMAND ----------

# Your frequency model here (or let Genie Code write it in this cell)


# COMMAND ----------

check_relativities(freq_rel, "frequency")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3 · Translate the severity model
# MAGIC > *Now translate the severity GLM the same way: Gamma family, log link, only policies with claims, weighted by
# MAGIC > claim_count as in R's `weights =`. Put the result in `sev_rel` with the same columns.*

# COMMAND ----------

# Your severity model here


# COMMAND ----------

check_relativities(sev_rel, "severity")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4 · Price the sample quotes
# MAGIC > *Read `{FQ}.lab_sample_quotes`, predict expected frequency for one year of exposure and expected severity with
# MAGIC > the two models, and build `quotes` with columns `quote_id`, `exp_frequency`, `exp_severity`, and
# MAGIC > `risk_premium` = frequency × severity rounded to 2 decimals.*

# COMMAND ----------

# Your pricing code here


# COMMAND ----------

check_premiums(quotes)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 5 · Govern: save the relativities where the rating team (and auditors) can find them
# MAGIC > *Save `freq_rel` and `sev_rel` as Delta tables `lab_frequency_relativities` and `lab_severity_relativities` in
# MAGIC > `{FQ}`, with a table comment saying which model and date produced them.*
# MAGIC
# MAGIC Then open **Catalog** (left bar), find your tables and look at **History** and **Lineage**.

# COMMAND ----------

# Your save code here


# COMMAND ----------

# MAGIC %md
# MAGIC ## ★ Stretch (pick one)
# MAGIC 1. **Rating in SQL:** ask Genie Code for a SQL query that prices `lab_sample_quotes` by joining your two
# MAGIC    relativity tables (intercept × the four factor relativities). Do you get the same premiums?
# MAGIC 2. **Version the model:** ask Genie Code to log the frequency model with MLflow and register it in Unity Catalog
# MAGIC    as `{FQ}.lab_motor_frequency_glm`.
# MAGIC 3. **Break it on purpose:** drop the offset, or use alphabetical base levels, and run the check again. That
# MAGIC    shows why the reconcile step is not optional.
# MAGIC
# MAGIC ## What you just did
# MAGIC **Understand → translate → reconcile → govern.** The AI wrote most of the code; the **check against the
# MAGIC original's answers** is what makes it safe to switch over. At scale it's the same loop: an inventory of
# MAGIC scripts, AI-assisted conversion, an automated reconcile for each one.

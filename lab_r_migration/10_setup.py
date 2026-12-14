# Databricks notebook source
# MAGIC %md
# MAGIC # 10 · Setup for the R → Databricks lab (runs automatically from the lab)
# MAGIC Loads the policy extract, the sample quotes and the **answers the original R script produced**
# MAGIC into governed tables in your schema, and defines the `check_*` helpers the lab uses.
# MAGIC Safe to re-run.

# COMMAND ----------

# MAGIC %run ../notebooks/00_config

# COMMAND ----------

import os
import pandas as pd

# Find the lab folder whether this runs directly or via %run from another folder
_cands = [os.getcwd(), os.path.join(os.getcwd(), "..", "lab_r_migration")]
HERE = next((os.path.abspath(c) for c in _cands if os.path.exists(os.path.join(c, "data", "motor_policies.csv"))), None)
assert HERE, "Can't find lab_r_migration/data. Open this notebook from inside the cloned Git folder."
STR = {"age_band": str, "vehicle_group": str, "region": str, "ncd_band": str, "quote_id": str}

def _load(rel_path, table):
    pdf = pd.read_csv(os.path.join(HERE, rel_path), dtype=STR)
    spark.createDataFrame(pdf).write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(f"{FQ}.{table}")
    return len(pdf)

for rel_path, table in [
    ("data/motor_policies.csv", "lab_motor_policies"),
    ("data/sample_quotes.csv", "lab_sample_quotes"),
    ("reference/r_frequency_relativities.csv", "lab_r_frequency_relativities"),
    ("reference/r_severity_relativities.csv", "lab_r_severity_relativities"),
    ("reference/r_quote_premiums.csv", "lab_r_quote_premiums"),
]:
    print(f"{FQ}.{table:<30} {_load(rel_path, table):>6,} rows")

LEGACY_R = open(os.path.join(HERE, "legacy/motor_pricing_glm.R")).read()

# COMMAND ----------

# The answer checkers. They compare your result with what the original R script produced.
def _hint(name, merged):
    base = merged[(merged["relativity_r"] == 1.0) & (merged["factor"] != "(intercept)")]
    if (abs(base["relativity_you"] - 1) > 1e-6).any():
        return ("Your base levels differ from R's. The R script sets them with relevel(): "
                "age 36-50, vehicle B, region 'Rest of Ireland', NCD 0.")
    icpt = merged[merged["factor"] == "(intercept)"]
    if name == "frequency" and len(icpt) and icpt["relativity_you"].notna().all():
        ratio = float(icpt["relativity_you"].iloc[0] / icpt["relativity_r"].iloc[0])
        if abs(ratio - 1) > 0.10:
            return ("The intercept (base claim rate) is far off. Check the exposure offset: "
                    "offset = log(exposure), not exposure as a feature and not missing.")
    if name == "severity":
        return "Severity is off: R uses a Gamma GLM with a log link, policies with claims only, weighted by claim_count."
    return "Compare your model formula, family and link with the R script."

def check_relativities(your_df, which="frequency", tol=1e-4):
    """your_df: pandas DataFrame with columns factor, level, relativity (intercept row: factor='(intercept)').
    tol=1e-4 (0.01%): R and Python solvers stop iterating at slightly different points (~1e-6 apart);
    a real rating engine uses 4 decimals, so this is the honest bar. The premiums are checked to the cent."""
    ref = spark.table(f"{FQ}.lab_r_{which}_relativities").toPandas()
    you = your_df[["factor", "level", "relativity"]].copy()
    you.loc[you["factor"] == "(intercept)", "level"] = "(base)"
    m = ref.merge(you, on=["factor", "level"], how="left", suffixes=("_r", "_you"))
    missing = m["relativity_you"].isna()
    m["ok"] = (~missing) & ((m["relativity_you"] - m["relativity_r"]).abs() <= tol * m["relativity_r"].abs())
    display(m.assign(result=m["ok"].map({True: "✅", False: "❌"})))
    if m["ok"].all():
        print(f"✅ {which.title()} model matches the original R script on all {len(m)} rows.")
    elif missing.any():
        print(f"❌ {missing.sum()} rows not found. Name factors and levels exactly like the data (e.g. factor 'age_band', level '18-25').")
    else:
        print(f"❌ {(~m['ok']).sum()} of {len(m)} rows differ. Hint: {_hint(which, m)}")
    return bool(m["ok"].all())

def check_premiums(your_df):
    """your_df: pandas DataFrame with columns quote_id, risk_premium."""
    ref = spark.table(f"{FQ}.lab_r_quote_premiums").toPandas()
    m = ref[["quote_id", "risk_premium"]].merge(your_df[["quote_id", "risk_premium"]], on="quote_id",
                                                how="left", suffixes=("_r", "_you"))
    m["ok"] = (m["risk_premium_you"] - m["risk_premium_r"]).abs() <= 0.01
    display(m.assign(result=m["ok"].map({True: "✅", False: "❌"})))
    print("✅ Every quote prices to the cent, same as R." if m["ok"].all()
          else "❌ Some quotes differ. Did you price with exposure = 1 (one year)?")
    return bool(m["ok"].all())

print("Checkers ready: check_relativities(df, 'frequency' | 'severity'), check_premiums(df)")

# COMMAND ----------

# Ready-to-paste Genie Code prompts, with YOUR table names filled in
PROMPTS = {
    1: "Explain the R script printed in this notebook to a pricing analyst: what each model is, the base levels, the offset and the weights.",
    2: (f"Translate the frequency GLM from the R script in this notebook into Python with statsmodels. "
        f"Read the table {FQ}.lab_motor_policies with spark and convert it to pandas. Keep the same base levels as the R "
        f"relevel() calls (age_band '36-50', vehicle_group 'B', region 'Rest of Ireland', ncd_band '0'), the Poisson family "
        f"with log link and log(exposure) as an offset. Then build a pandas DataFrame freq_rel with columns factor, level, "
        f"relativity (exp of each coefficient): one row per level of each factor, base levels with relativity 1, plus a row "
        f"with factor '(intercept)' for the intercept."),
    3: ("Now translate the severity GLM the same way: Gamma family, log link, only policies with claim_count > 0, weighted "
        "by claim_count as in R's weights = (use var_weights in statsmodels). Put the result in sev_rel with the same "
        "columns factor, level, relativity."),
    4: (f"Read {FQ}.lab_sample_quotes into pandas. Predict expected frequency for one year of exposure (offset 0) and "
        f"expected severity with the two models, and build a DataFrame quotes with columns quote_id, exp_frequency, "
        f"exp_severity and risk_premium = exp_frequency * exp_severity rounded to 2 decimals."),
    5: (f"Save freq_rel and sev_rel as Delta tables {FQ}.lab_frequency_relativities and {FQ}.lab_severity_relativities "
        f"(overwrite), each with a table comment saying which model produced it and today's date."),
}

def prompt(step):
    print(f"Step {step}: copy everything below into Genie Code\n" + "-" * 60 + f"\n{PROMPTS[step]}\n" + "-" * 60)

print(f"Prompts ready: run prompt(1) ... prompt(5). Your tables are in {FQ}")

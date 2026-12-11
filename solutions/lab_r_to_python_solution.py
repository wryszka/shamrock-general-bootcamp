# Databricks notebook source
# MAGIC %md
# MAGIC # Solution · R → Python pricing GLM (facilitator copy)
# MAGIC A reference translation that passes all three checks. Attendees should get here with Genie Code, not by copying.

# COMMAND ----------

# MAGIC %pip install statsmodels --quiet

# COMMAND ----------

# MAGIC %run ../lab_r_migration/10_setup

# COMMAND ----------

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf

pol = spark.table(f"{FQ}.lab_motor_policies").toPandas()

BASES = {"age_band": "36-50", "vehicle_group": "B", "region": "Rest of Ireland", "ncd_band": "0"}

def term(f):
    return f"C({f}, Treatment(reference='{BASES[f]}'))"

def tidy(result, factors, data):
    rows = [{"factor": "(intercept)", "level": "(base)", "relativity": float(np.exp(result.params["Intercept"]))}]
    for f in factors:
        for lv in sorted(data[f].unique()):
            name = f"{term(f)}[T.{lv}]"
            rows.append({"factor": f, "level": lv,
                         "relativity": 1.0 if lv == BASES[f] else float(np.exp(result.params[name]))})
    return pd.DataFrame(rows)

# Frequency: Poisson, log link, log(exposure) offset
F_FACT = ["age_band", "vehicle_group", "region", "ncd_band"]
freq = smf.glm("claim_count ~ " + " + ".join(term(f) for f in F_FACT), data=pol,
               family=sm.families.Poisson(), offset=np.log(pol["exposure"])).fit()
freq_rel = tidy(freq, F_FACT, pol)
check_relativities(freq_rel, "frequency")

# COMMAND ----------

# Severity: Gamma, log link, claims only, weighted by claim_count (R's prior weights = var_weights)
S_FACT = ["age_band", "vehicle_group", "region"]
sev_data = pol[pol["claim_count"] > 0].reset_index(drop=True)
sev = smf.glm("avg_claim_cost ~ " + " + ".join(term(f) for f in S_FACT), data=sev_data,
              family=sm.families.Gamma(link=sm.families.links.Log()),
              var_weights=sev_data["claim_count"]).fit()
sev_rel = tidy(sev, S_FACT, sev_data)
check_relativities(sev_rel, "severity")

# COMMAND ----------

q = spark.table(f"{FQ}.lab_sample_quotes").toPandas()
quotes = q.assign(
    exp_frequency=freq.predict(q, offset=np.zeros(len(q))),   # one year of exposure: log(1) = 0
    exp_severity=sev.predict(q),
)
quotes["risk_premium"] = (quotes["exp_frequency"] * quotes["exp_severity"]).round(2)
ok_q = check_premiums(quotes)

# COMMAND ----------

for df, name, what in [(freq_rel, "lab_frequency_relativities", "Poisson frequency GLM"),
                       (sev_rel, "lab_severity_relativities", "Gamma severity GLM")]:
    spark.createDataFrame(df).write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(f"{FQ}.{name}")
    spark.sql(f"COMMENT ON TABLE {FQ}.{name} IS 'Relativities from the {what}, translated from the legacy R script and reconciled to it'")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Stretch 1: rating in SQL (same premiums)

# COMMAND ----------

sql_prem = spark.sql(f"""
WITH f AS (SELECT * FROM {FQ}.lab_frequency_relativities),
     s AS (SELECT * FROM {FQ}.lab_severity_relativities)
SELECT q.quote_id,
  ROUND(
    (SELECT relativity FROM f WHERE factor = '(intercept)')
    * fa.relativity * fv.relativity * fr.relativity * fn.relativity
    * (SELECT relativity FROM s WHERE factor = '(intercept)')
    * sa.relativity * sv.relativity * sr.relativity, 2) AS risk_premium
FROM {FQ}.lab_sample_quotes q
JOIN f fa ON fa.factor = 'age_band'      AND fa.level = q.age_band
JOIN f fv ON fv.factor = 'vehicle_group' AND fv.level = q.vehicle_group
JOIN f fr ON fr.factor = 'region'        AND fr.level = q.region
JOIN f fn ON fn.factor = 'ncd_band'      AND fn.level = q.ncd_band
JOIN s sa ON sa.factor = 'age_band'      AND sa.level = q.age_band
JOIN s sv ON sv.factor = 'vehicle_group' AND sv.level = q.vehicle_group
JOIN s sr ON sr.factor = 'region'        AND sr.level = q.region
ORDER BY q.quote_id""").toPandas()
ok_sql = check_premiums(sql_prem)

# COMMAND ----------

ok = (check_relativities(freq_rel, "frequency") and check_relativities(sev_rel, "severity") and ok_q and ok_sql)
assert ok, "Solution no longer reconciles to the R reference"
dbutils.notebook.exit("ALL CHECKS PASS")

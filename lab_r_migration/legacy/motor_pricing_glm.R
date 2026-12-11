# ---------------------------------------------------------------------------
# motor_pricing_glm.R  ·  Shamrock General Pricing team  ·  "legacy" version
# Runs in RStudio against the monthly policy extract from the old warehouse.
# Frequency x severity GLM -> relativities -> risk premium for sample quotes.
# ---------------------------------------------------------------------------

pol <- read.csv("motor_policies_extract.csv", stringsAsFactors = TRUE)

# Base levels chosen by the pricing team (NOT R's alphabetical default)
pol$age_band      <- relevel(pol$age_band,      ref = "36-50")
pol$vehicle_group <- relevel(pol$vehicle_group, ref = "B")
pol$region        <- relevel(pol$region,        ref = "Rest of Ireland")
pol$ncd_band      <- factor(pol$ncd_band, levels = c("0", "1-2", "3-4", "5+"))

# 1. Claim frequency: Poisson, log link, exposure as an offset
freq_glm <- glm(claim_count ~ age_band + vehicle_group + region + ncd_band,
                offset = log(exposure),
                family = poisson(link = "log"),
                data   = pol)

# 2. Claim severity: Gamma, log link, on policies with claims, weighted by claim count
sev_data <- subset(pol, claim_count > 0)
sev_glm  <- glm(avg_claim_cost ~ age_band + vehicle_group + region,
                weights = claim_count,
                family  = Gamma(link = "log"),
                data    = sev_data)

# 3. Relativities table (what goes into the rating engine)
freq_rel <- data.frame(term = names(coef(freq_glm)), relativity = exp(coef(freq_glm)))
sev_rel  <- data.frame(term = names(coef(sev_glm)),  relativity = exp(coef(sev_glm)))
write.csv(freq_rel, "frequency_relativities.csv", row.names = FALSE)
write.csv(sev_rel,  "severity_relativities.csv",  row.names = FALSE)

# 4. Price the sample quotes: one year of exposure
quotes <- read.csv("sample_quotes.csv", stringsAsFactors = TRUE)
quotes$exposure       <- 1
quotes$exp_frequency  <- predict(freq_glm, newdata = quotes, type = "response")
quotes$exp_severity   <- predict(sev_glm,  newdata = quotes, type = "response")
quotes$risk_premium   <- round(quotes$exp_frequency * quotes$exp_severity, 2)
write.csv(quotes, "quote_risk_premiums.csv", row.names = FALSE)

print(quotes[, c("quote_id", "exp_frequency", "exp_severity", "risk_premium")])

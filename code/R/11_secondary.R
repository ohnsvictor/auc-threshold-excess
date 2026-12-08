# Secondary analyses that use regression models: S4, S5, S7, S8.
# Rscript 11_secondary.R sim|real
.dir <- dirname(sub("--file=", "", grep("--file=", commandArgs(FALSE), value = TRUE)[1]))
source(file.path(.dir, "functions.R"))
suppressPackageStartupMessages({library(quantreg); library(lme4); library(glmmTMB)})
cfg <- get_mode(); dir.create(cfg$out, recursive = TRUE, showWarnings = FALSE)
ai <- analysis_set(read_values(cfg, "ai"))
coef_tab <- function(est, se, names, exp = FALSE) {
  d <- data.table(term = names, estimate = est, lo = est - 1.96 * se, hi = est + 1.96 * se, p = 2 * pnorm(-abs(est / se)))
  if (exp) d[, c("estimate", "lo", "hi") := lapply(.SD, exp), .SDcols = c("estimate", "lo", "hi")]
  d[]
}

# ---- S4: internal-to-external difference within the abstract ------------------
# Abstract-level mean of internal-validation values minus mean of external values,
# model values only (role proposed or combined), sentence-level context.
s4 <- ai[role != "comparator" & context_sentence %in% c("internal", "external"),
         .(internal = mean(value[context_sentence == "internal"]), external = mean(value[context_sentence == "external"]),
           n_int = sum(context_sentence == "internal"), n_ext = sum(context_sentence == "external")),
         by = .(pmid, year, journal, area)][n_int > 0 & n_ext > 0]
s4[, drop := internal - external]
set.seed(SEED); bmed <- replicate(B_BOOT, median(sample(s4$drop, replace = TRUE)))
s4_sum <- data.table(abstracts = nrow(s4), median_drop = median(s4$drop), ci_lo = quantile(bmed, .025), ci_hi = quantile(bmed, .975),
                     q1 = quantile(s4$drop, .25), q3 = quantile(s4$drop, .75),
                     prop_lower_external = mean(s4$drop > 0), median_internal = median(s4$internal), median_external = median(s4$external))
m4 <- lmer(drop ~ I(year - 2019) + relevel(factor(area), "other") + (1 | journal), s4)
c4 <- coef(summary(m4))
fwrite(s4, file.path(cfg$out, "S4_pairs.csv")); fwrite(s4_sum, file.path(cfg$out, "S4_summary.csv"))
fwrite(coef_tab(c4[, 1], c4[, 2], rownames(c4)), file.path(cfg$out, "S4_model.csv"))

# ---- S5: small-study effect (quantile regression) -----------------------------
s5 <- ai[!is.na(n_patients) & n_patients > 0]
s5[, logn := log10(n_patients)][, yr := year - 2019]
s5[, ctx := relevel(factor(context_sentence), "unspecified")]
s5 <- s5[order(pmid)]
taus <- c(0.1, 0.5, 0.9)
# Frisch-Newton fits; 95% CIs from a cluster bootstrap of abstracts (500 replicates, percentile).
f5 <- value ~ logn + ctx + area + method + yr
X5 <- model.matrix(f5, s5); y5 <- s5$value
rows_by <- split(seq_len(nrow(s5)), s5$pmid); B5 <- 500
s5_out <- rbindlist(lapply(taus, function(tau) {
  est <- rq.fit.fnb(X5, y5, tau = tau)$coefficients
  set.seed(SEED + round(tau * 10))
  reps <- vapply(seq_len(B5), function(b) {
    i <- unlist(rows_by[sample.int(length(rows_by), replace = TRUE)], use.names = FALSE)
    rq.fit.fnb(X5[i, , drop = FALSE], y5[i], tau = tau)$coefficients
  }, est)
  data.table(tau = tau, term = colnames(X5), estimate = est, lo = apply(reps, 1, quantile, .025), hi = apply(reps, 1, quantile, .975))
}))
s5_out[, n_values := nrow(s5)][, n_abstracts := uniqueN(s5$pmid)]
fwrite(s5_out, file.path(cfg$out, "S5_quantile_regression.csv"))
# unadjusted lines for Figure 4B
s5_lines <- rbindlist(lapply(taus, function(tau) {
  m <- rq(value ~ logn, tau = tau, data = s5); data.table(tau = tau, intercept = coef(m)[1], slope = coef(m)[2]) }))
fwrite(s5_lines, file.path(cfg$out, "S5_lines.csv"))
fwrite(s5[, .(pmid, value, n_patients)], file.path(cfg$out, "S5_points.csv"))

# ---- S7: factors associated with lying at or above a threshold ---------------
near <- function(v, h) Reduce(`|`, lapply(THR, function(t) v >= t - h - 1e-9 & v < t + h - 1e-9))
s7 <- ai[near(value, 0.02)]
s7[, above := as.integer(Reduce(`|`, lapply(THR, function(t) value >= t - 1e-9 & value < t + 0.02 - 1e-9)))]
s7[, ctx := relevel(factor(context_sentence), "external")][, logn := log10(n_patients)]
for (v in c("area", "modality", "method", "region", "role")) s7[, (v) := factor(get(v))]
s7[, area := relevel(area, "other")]
f7 <- above ~ ctx + role + area + modality + method + radiology_journal + region + reports_ci + period + (1 | journal)
fit7 <- function(f, d, label) {
  m <- glmmTMB(f, family = binomial, data = d); cc <- summary(m)$coefficients$cond
  cbind(model = label, n_values = nobs(m), coef_tab(cc[, 1], cc[, 2], rownames(cc), exp = TRUE))
}
s7_out <- rbind(fit7(update(f7, . ~ . + logn), s7[!is.na(logn) & is.finite(logn)], "with sample size (complete cases)"),
                fit7(f7, s7, "without sample size (all values)"))
fwrite(s7_out, file.path(cfg$out, "S7_logistic.csv"))

# ---- S8: citations ------------------------------------------------------------
top <- ai[, .SD[which.max(value)], by = pmid]
s8 <- top[near(value, 0.01)]
s8[, above := as.integer(Reduce(`|`, lapply(THR, function(t) value >= t - 1e-9 & value < t + 0.01 - 1e-9)))]
s8 <- s8[!is.na(citation_count)]
m8 <- glmmTMB(citation_count ~ above + factor(year) + area + (1 | journal), family = nbinom2, data = s8)
c8 <- summary(m8)$coefficients$cond
s8_out <- cbind(n_abstracts = nrow(s8), coef_tab(c8[, 1], c8[, 2], rownames(c8), exp = TRUE))[term == "above"]
s8_desc <- s8[, .(abstracts = .N, median_rcr = median(rcr, na.rm = TRUE), q1_rcr = quantile(rcr, .25, na.rm = TRUE),
                  q3_rcr = quantile(rcr, .75, na.rm = TRUE), median_citations = median(citation_count)), by = above]
fwrite(s8_out, file.path(cfg$out, "S8_citation_model.csv")); fwrite(s8_desc, file.path(cfg$out, "S8_descriptive.csv"))

cat(sprintf("[%s] S4: %d abstracts, median drop %.3f | S5: slope at median %.3f | S7: %d values | S8: rate ratio %.2f\n", cfg$mode,
            nrow(s4), s4_sum$median_drop, s5_out[tau == .5 & term == "logn"]$estimate, nrow(s7), s8_out$estimate))

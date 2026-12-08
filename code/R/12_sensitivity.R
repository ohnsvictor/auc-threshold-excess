# Sensitivity analyses 1-9 of the preregistration, plus context with abstract-level inference.
# Rscript 12_sensitivity.R sim|real
.dir <- dirname(sub("--file=", "", grep("--file=", commandArgs(FALSE), value = TRUE)[1]))
source(file.path(.dir, "functions.R"))
cfg <- get_mode(); dir.create(cfg$out, recursive = TRUE, showWarnings = FALSE)
raw <- read_values(cfg, "ai"); ai <- analysis_set(raw); grid <- make_grid()
keep <- c("excess_pooled", "deficit_pooled", "excess_0.70", "excess_0.80", "excess_0.90", "placebo_excess_pooled")

run <- function(d, label, model = MODEL_PRIMARY, g = grid, width = 0.01, excl = g$excl, seed = SEED + 10) {
  fn <- function(cl) er_stats(cl[[1]], g, model, excl)[keep]
  bt <- cluster_boot(list(d), g, fn, seed = seed, width = width)
  cbind(analysis = label, abstracts = uniqueN(d$pmid), values = nrow(d), ci_table(bt))
}
loc <- function(h, deg) list(type = "local", h = h, deg = deg)
# wider "donut": bins within 0.02 of a threshold or placebo are left out of the fit
wide <- Reduce(`|`, lapply(c(THR, PLA), function(t) grid$lo >= t - 0.02 - 1e-9 & grid$lo < t + 0.02 - 1e-9))
dfc <- choose_df(count_vec(ai$value, grid), grid); fwrite(dfc$table, file.path(cfg$out, "spline_df_aic.csv"))
set.seed(SEED)
res <- rbind(
  run(ai, "Primary analysis"),
  run(ai[decimals >= 3], "1. Three or more decimals only"),
  run(ai[decimals == 2], "2. Two decimals only"),
  run(ai[, .SD[which.max(value)], by = pmid], "3a. One value per abstract: highest"),
  run(ai[, .SD[which.min(idx)], by = pmid], "3b. One value per abstract: first reported"),
  run(ai[, .SD[sample.int(.N, 1)], by = pmid], "3c. One value per abstract: random"),
  run(ai[role == "proposed"], "4. Proposed-model values only"),
  run(ai[year <= 2025], "5. Excluding 2026"),
  run(ai[!retracted & !mass_retraction_journal], "6. Excluding retracted and mass-retraction journals"),
  run(analysis_set(raw, metrics = c("roc", "cindex")), "7. Including C-statistic and C-index"),
  run(ai, "8a. Local fit, window of 0.06", loc(0.06, 2)),
  run(ai, "8a. Local fit, window of 0.08", loc(0.08, 2)),
  run(ai, "8a. Local cubic fit, window of 0.08", loc(0.08, 3)),
  run(ai, "8b. Local fit, window of 0.08, bins within 0.02 of a threshold left out", loc(0.08, 2), excl = wide),
  run(ai, sprintf("8c. Global spline (df = %d by AIC)", dfc$df), list(type = "spline", df = dfc$df)),
  run(ai, "8d. Kernel density estimate", list(type = "kde")),
  run(ai[decimals >= 3], "8e. Bins of 0.005 (values with three or more decimals)", g = make_grid(0.005), width = 0.005),
  run(ai[range_endpoint == FALSE], "9. Excluding range endpoints"))
fwrite(res, file.path(cfg$out, "sensitivity.csv"))

# S1 with abstract-level inference of context
f <- function(cl) { a <- er_stats(cl$internal, grid)["excess_pooled"]; b <- er_stats(cl$external, grid)["excess_pooled"]
  c(internal = unname(a), external = unname(b), ratio = unname(a / b)) }
bt <- cluster_boot(list(internal = ai[ctx2_abs == "internal"], external = ai[ctx2_abs == "external"]), grid, f, seed = SEED + 11)
s1 <- cbind(analysis = "S1 with abstract-level context", ci_table(bt),
            values = c(ai[ctx2_abs == "internal", .N], ai[ctx2_abs == "external", .N], NA))
fwrite(s1, file.path(cfg$out, "sensitivity_context.csv"))
print(res[stat == "excess_pooled", .(analysis, values, est = round(estimate, 3), lo = round(lo, 3), hi = round(hi, 3))])
print(s1)

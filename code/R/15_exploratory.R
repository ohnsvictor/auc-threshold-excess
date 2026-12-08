# EXPLORATORY analyses, written after the results of the protocol analyses were seen.
# They are not part of the protocol and are labelled post hoc wherever they are reported.
#   (1) Threshold scan: the same step statistic at every cut point from 0.60 to 0.95,
#       so 0.70, 0.80 and 0.90 can be compared with all other positions.
#   (2) Step at each threshold by subgroup.
#   (3) Displaced values: how many values are missing below and in excess above.
#   (4) Last-digit frequencies (digit preference and the trailing-zero artefact).
# Rscript 15_exploratory.R sim|real
.dir <- dirname(sub("--file=", "", grep("--file=", commandArgs(FALSE), value = TRUE)[1]))
source(file.path(.dir, "functions.R"))
cfg <- get_mode(); out <- file.path(cfg$out, "exploratory"); dir.create(out, recursive = TRUE, showWarnings = FALSE)
grid <- make_grid()
ai <- analysis_set(read_values(cfg, "ai")); ctrl <- analysis_set(read_values(cfg, "ctrl"))

# ---- (1) threshold scan -------------------------------------------------------
# Step ratio at cut c = (observed/expected just above c) / (observed/expected just below c).
# Local quadratic fit within +/-0.07 of c; only the two bins next to c are left out.
cuts <- round(seq(0.60, 0.95, 0.01), 2)
scan_stats <- function(cnt) {
  o <- unlist(lapply(cuts, function(c0) {
    ex <- grid$lo >= c0 - 0.01 - 1e-9 & grid$lo < c0 + 0.01 - 1e-9
    e <- local_expected(cnt, grid, c0, 0.07, 2, excl = ex); a <- sel_above(grid, c0); b <- sel_below(grid, c0)
    c(cnt[a] / e[a], cnt[b] / e[b], (cnt[a] / e[a]) / (cnt[b] / e[b])) }))
  setNames(o, paste(rep(c("above", "below", "step"), length(cuts)), rep(sprintf("%.2f", cuts), each = 3), sep = "|"))
}
scan <- function(d, label, seed) {
  t0 <- ci_table(cluster_boot(list(d), grid, function(cl) scan_stats(cl[[1]]), B = 1000, seed = seed))
  t0[, c("stat", "cut") := tstrsplit(stat, "|", fixed = TRUE)][, cut := as.numeric(cut)]
  cbind(group = label, values = nrow(d), t0)
}
sc <- rbind(scan(ai, "Imaging AI, all values", 1), scan(ai[decimals >= 3], "Imaging AI, three or more decimals", 2),
            scan(ctrl, "Control, all values", 3), scan(ctrl[decimals >= 3], "Control, three or more decimals", 4))
sc[, threshold := cut %in% THR]
# where do the thresholds rank among the 33 other cut points?
rk <- sc[stat == "step", .(cut, estimate, rank_from_top = frank(-estimate), n_cuts = .N), by = group][cut %in% THR]
fwrite(sc, file.path(out, "threshold_scan.csv")); fwrite(rk, file.path(out, "threshold_scan_ranks.csv"))

# ---- (2) subgroups ------------------------------------------------------------
step3 <- function(cnt) { s <- er_stats(cnt, grid)
  c(`0.70` = unname(s["excess_0.70"] / s["deficit_0.70"]), `0.80` = unname(s["excess_0.80"] / s["deficit_0.80"]),
    `0.90` = unname(s["excess_0.90"] / s["deficit_0.90"]), Pooled = unname(s["excess_pooled"] / s["deficit_pooled"])) }
ai[, dec_group := fifelse(decimals == 2, "2 decimals", "3 or more decimals")]
ai[, ctx_group := fcase(context_sentence %in% c("training", "internal"), "Development or internal", context_sentence == "external", "External", default = "Not stated")]
ai[, radiology := fifelse(radiology_journal, "Radiology journal", "Other journal")]
ai[, ci_group := fifelse(reports_ci, "Reports a CI", "No CI")]
vars <- c(Overall = "all", Decimals = "dec_group", `Validation context` = "ctx_group", Role = "role", Method = "method", Period = "period",
          Region = "region", `Journal type` = "radiology", `CI reporting` = "ci_group", `Clinical area` = "area", Modality = "modality")
ai[, all := "All values"]
sub <- rbindlist(lapply(names(vars), function(v) rbindlist(lapply(sort(unique(na.omit(as.character(ai[[vars[v]]])))), function(l) {
  d <- ai[get(vars[v]) == l]; if (nrow(d) < 2000) return(NULL)
  t0 <- ci_table(cluster_boot(list(d), grid, function(cl) step3(cl[[1]]), B = 500, seed = 7))
  cbind(variable = v, level = l, values = nrow(d), t0) }))))
fwrite(sub, file.path(out, "subgroup_steps.csv"))

# ---- (3) displaced values -----------------------------------------------------
disp <- function(d, label) { cnt <- count_vec(d$value, grid)
  bt <- cluster_boot(list(d), grid, function(cl) unlist(lapply(THR, function(t) { e <- local_expected(cl[[1]], grid, t)
    a <- sel_above(grid, t); b <- sel_below(grid, t); setNames(c(e[b] - cl[[1]][b], cl[[1]][a] - e[a]), paste(c("missing_below", "excess_above"), t, sep = "|")) })), B = 1000, seed = 9)
  t0 <- ci_table(bt); t0[, c("stat", "threshold") := tstrsplit(stat, "|", fixed = TRUE)]; cbind(group = label, values = nrow(d), t0) }
fwrite(rbind(disp(ai, "Imaging AI, all values"), disp(ai[decimals >= 3], "Imaging AI, three or more decimals"),
             disp(ctrl, "Control, all values"), disp(ctrl[decimals >= 3], "Control, three or more decimals")), file.path(out, "displaced_values.csv"))

# ---- (4) last digit -----------------------------------------------------------
raw <- read_values(cfg, "ai"); rc <- read_values(cfg, "ctrl")
ld <- function(d, label) { d <- d[metric == "roc" & value >= 0.5 & value <= 0.999]
  rbind(d[decimals == 2, .(decimals = "2", digit = round(value * 100) %% 10)], d[decimals == 3, .(decimals = "3", digit = round(value * 1000) %% 10)])[
    , .N, by = .(decimals, digit)][, prop := N / sum(N), by = decimals][order(decimals, digit)][, group := label] }
fwrite(rbind(ld(raw, "Imaging AI"), ld(rc, "Control")), file.path(out, "last_digit.csv"))
one <- function(d, label) d[metric == "roc" & decimals == 1 & value >= 0.5, .N, by = value][order(value)][, group := label]
fwrite(rbind(one(raw, "Imaging AI"), one(rc, "Control")), file.path(out, "one_decimal_values.csv"))
options(width = 200); print(rk); print(sub[stat == "Pooled", .(variable, level, values, step = sprintf("%.2f (%.2f, %.2f)", estimate, lo, hi))])

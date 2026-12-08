# Primary analysis (H1) and the analyses that share its machinery:
# S1 context, S2 control corpus, S3 placebo thresholds, S6 periods, H7 role.
# Rscript 10_primary.R sim|real
.dir <- dirname(sub("--file=", "", grep("--file=", commandArgs(FALSE), value = TRUE)[1]))
source(file.path(.dir, "functions.R"))
cfg <- get_mode(); dir.create(cfg$out, recursive = TRUE, showWarnings = FALSE)

grid <- make_grid()
ai   <- analysis_set(read_values(cfg, "ai"))
ctrl <- analysis_set(read_values(cfg, "ctrl"))

cnt_ai <- count_vec(ai$value, grid)
stat1 <- function(cl) er_stats(cl[[1]], grid)

# ---- H1, S3: whole AI corpus; S2: control corpus
bt_ai   <- cluster_boot(list(all = ai), grid, stat1)
bt_ctrl <- cluster_boot(list(all = ctrl), grid, stat1, seed = SEED + 1)
res <- rbind(ci_table(bt_ai, "AI, all values"), ci_table(bt_ctrl, "Control, all values"))
res <- rbind(res, ratio_ci(bt_ai, bt_ctrl, "Ratio AI / control"))

# ---- S1: context (sentence-level), same abstracts resampled for both groups
ctx_groups <- function(d, col) list(internal = d[get(col) == "internal"], external = d[get(col) == "external"])
stat_ctx <- function(cl) {
  a <- er_stats(cl$internal, grid); b <- er_stats(cl$external, grid)
  c(setNames(a, paste0("internal|", names(a))), setNames(b, paste0("external|", names(b))),
    setNames(a / b, paste0("ratio|", names(a))))
}
split_ctx <- function(bt, labels) {
  t0 <- ci_table(bt); t0[, c("g", "stat") := tstrsplit(stat, "|", fixed = TRUE)]
  t0[, group := labels[g]][, g := NULL]; setcolorder(t0, "group"); t0
}
bt_ctx <- cluster_boot(ctx_groups(ai, "ctx2"), grid, stat_ctx, seed = SEED + 2)
res <- rbind(res, split_ctx(bt_ctx, c(internal = "AI, development or internal", external = "AI, external",
                                      ratio = "Ratio internal / external")))

# ---- S6: periods; H7: role (each stratum vs its own expected curve)
strata <- function(d, col, prefix) {
  lv <- sort(unique(na.omit(as.character(d[[col]]))))
  g <- setNames(lapply(lv, function(l) d[get(col) == l]), lv)
  bt <- cluster_boot(g, grid, function(cl) unlist(lapply(names(cl), function(n) {
    s <- er_stats(cl[[n]], grid); setNames(s, paste0(n, "|", names(s))) })), seed = SEED + 3)
  t0 <- ci_table(bt); t0[, c("g", "stat") := tstrsplit(stat, "|", fixed = TRUE)]
  t0[, group := paste0(prefix, g)][, g := NULL]; setcolorder(t0, "group"); t0
}
res <- rbind(res, strata(ai, "period", "AI, "), strata(ctrl, "period", "Control, "), strata(ai, "role", "AI, role: "))

# ---- counts behind each ratio, and the fitted curves (for Figure 2)
curve <- function(d, label) {
  cnt <- count_vec(d$value, grid)
  data.table(group = label, lo = grid$lo, mid = grid$mid, observed = cnt,
             expected = display_curve(cnt, grid), excl = grid$excl)
}
curves <- rbind(curve(ai, "AI, all values"), curve(ai[ctx2 == "internal"], "AI, development or internal"),
                curve(ai[ctx2 == "external"], "AI, external"), curve(ctrl, "Control, all values"))
# pointwise 95% band of the expected curve (bootstrap of abstracts)
band <- function(d, label, seed) {
  bt <- cluster_boot(list(d), grid, function(cl) setNames(display_curve(cl[[1]], grid), grid$lo), B = 1000, seed = seed)
  q <- apply(bt$reps, 2, quantile, c(.025, .975), na.rm = TRUE); data.table(group = label, lo = grid$lo, exp_lo = q[1, ], exp_hi = q[2, ])
}
bands <- rbind(band(ai, "AI, all values", 1), band(ai[ctx2 == "internal"], "AI, development or internal", 2),
               band(ai[ctx2 == "external"], "AI, external", 3), band(ctrl, "Control, all values", 4))
curves <- merge(curves, bands, by = c("group", "lo"), sort = FALSE)

# ---- caliper test
cal <- rbind(cbind(group = "AI, all values", caliper(cnt_ai, grid)),
             {cc <- count_vec(ctrl$value, grid); cbind(group = "Control, all values", caliper(cc, grid))})

n_tab <- rbind(
  data.table(group = "AI, all values", abstracts = uniqueN(ai$pmid), values = nrow(ai)),
  data.table(group = "AI, development or internal", abstracts = uniqueN(ai[ctx2 == "internal"]$pmid), values = ai[ctx2 == "internal", .N]),
  data.table(group = "AI, external", abstracts = uniqueN(ai[ctx2 == "external"]$pmid), values = ai[ctx2 == "external", .N]),
  data.table(group = "Control, all values", abstracts = uniqueN(ctrl$pmid), values = nrow(ctrl)))

# ---- S6 (descriptive): proportion of values >= 0.90 by year, cluster bootstrap by abstract
prop90 <- function(d, label) rbindlist(lapply(sort(unique(d$year)), function(y) {
  a <- d[year == y, .(k = sum(value >= 0.90), n = .N), by = pmid]
  set.seed(SEED + y); b <- replicate(1000, {i <- sample.int(nrow(a), replace = TRUE); sum(a$k[i]) / sum(a$n[i])})
  data.table(group = label, year = y, values = sum(a$n), prop = sum(a$k) / sum(a$n), lo = quantile(b, .025), hi = quantile(b, .975))
}))
fwrite(rbind(prop90(ai, "AI"), prop90(ctrl, "Control")), file.path(cfg$out, "prop90_by_year.csv"))

fwrite(res, file.path(cfg$out, "excess_ratios.csv"))
fwrite(curves, file.path(cfg$out, "curves.csv"))
fwrite(cal, file.path(cfg$out, "caliper.csv"))
fwrite(n_tab, file.path(cfg$out, "n_by_group.csv"))

h1 <- res[group == "AI, all values" & stat == "excess_pooled"]
cat(sprintf("[%s] H1 pooled excess ratio = %s | supported: %s\n", cfg$mode,
            fmt_ci(h1$estimate, h1$lo, h1$hi), h1$lo > 1))

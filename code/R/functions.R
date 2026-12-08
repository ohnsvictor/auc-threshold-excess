# Core functions: binning, expected distribution, excess ratios, cluster bootstrap.
# Every specification here follows section 5 of the protocol.
suppressPackageStartupMessages({
  library(splines); library(data.table); library(Matrix)
})

THR <- c(0.70, 0.80, 0.90)       # thresholds
PLA <- c(0.75, 0.85)             # placebo thresholds
B_BOOT <- 2000
SEED <- 20261208

# ---- run mode and locks ------------------------------------------------------
# Rscript <script>.R sim|real
get_mode <- function() {
  a <- commandArgs(TRUE)
  mode <- if (length(a)) a[1] else "sim"
  stopifnot(mode %in% c("sim", "real"))
  root <- normalizePath(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(FALSE), value = TRUE)[1])), "..", ".."))
  if (mode == "real" && !file.exists(file.path(root, "Dados", "PROTOCOL_DEPOSIT.txt")))
    stop("Real data are locked until the protocol is publicly deposited: create Dados/PROTOCOL_DEPOSIT.txt with the commit, URL and date.")
  list(mode = mode, root = root,
       data = file.path(root, "Dados", if (mode == "sim") "sim" else "analysis"),
       out  = file.path(root, "Resultados", if (mode == "sim") "sim" else "final"))
}

read_values <- function(cfg, corpus) {
  d <- fread(cmd = paste("gzip -dc", shQuote(file.path(cfg$data, sprintf("values_%s.csv.gz", corpus)))), colClasses = list(character = c("pmid", "journal")))
  d[, context_sentence := fifelse(context_source == "sentence", context, "unspecified")]
  d[, ctx2 := fcase(context_sentence %in% c("training", "internal"), "internal",
                    context_sentence == "external", "external", default = NA_character_)]
  d[, ctx2_abs := fcase(context %in% c("training", "internal"), "internal",
                        context == "external", "external", default = NA_character_)]
  d[, period := cut(year, c(2011, 2017, 2020, 2023, 2026),
                    labels = c("2012-2017", "2018-2020", "2021-2023", "2024-2026"))]
  d[]
}

# Analysis set: AUC/AUROC point estimates, >=2 decimals, 0.50 to 0.999.
analysis_set <- function(d, metrics = "roc", min_dec = 2) {
  d[d$metric %in% metrics & d$decimals >= min_dec & d$value >= 0.50 & d$value <= 0.999]
}

# ---- binning -----------------------------------------------------------------
# Integer arithmetic on thousandths avoids floating-point errors at bin edges.
bin_id <- function(v, width = 0.01) floor(round(v * 1000) / round(width * 1000) + 1e-9)

make_grid <- function(width = 0.01) {
  n <- round(0.5 / width); id <- round(0.5 / width) + 0:(n - 1)
  g <- data.table(id = id, lo = round(id * width, 3)); g[, mid := lo + width / 2]
  all_t <- c(THR, PLA)
  g[, excl := Reduce(`|`, lapply(all_t, function(t) lo >= t - 0.01 - 1e-9 & lo < t + 0.01 - 1e-9))]
  g[]
}
count_vec <- function(v, grid, width = 0.01) tabulate(match(bin_id(v, width), grid$id), nbins = nrow(grid))
sel_above <- function(grid, t) grid$lo >= t - 1e-9 & grid$lo < t + 0.01 - 1e-9
sel_below <- function(grid, t) grid$lo >= t - 0.01 - 1e-9 & grid$lo < t - 1e-9

# ---- expected distribution ---------------------------------------------------
# PRIMARY model: local quadratic Poisson regression of bin counts on bin midpoint,
# fitted separately around each threshold (bins within +/-0.07), leaving out the 10
# threshold and placebo bins, which are then predicted. Chosen by simulation before the protocol
# was deposited: a single global spline gave false excess where the distribution bends
# (see sim_power.R and the protocol).
MODEL_PRIMARY <- list(type = "local", h = 0.07, deg = 2)

local_expected <- function(cnt, grid, c0, h = 0.07, deg = 2, excl = grid$excl) {
  w <- grid$lo >= c0 - h - 1e-9 & grid$lo < c0 + h - 1e-9
  k <- w & !excl
  X <- outer(grid$mid - c0, 0:deg, `^`)
  f <- suppressWarnings(glm.fit(X[k, , drop = FALSE], cnt[k], family = poisson()))
  e <- as.vector(exp(X %*% f$coefficients)); e[!w] <- NA
  e
}
# Global natural cubic spline (the approach of White et al.; sensitivity analysis).
fit_spline <- function(cnt, grid, df, excl = grid$excl) {
  X <- cbind(1, ns(grid$mid, df = df))            # knots fixed by the full grid
  f <- suppressWarnings(glm.fit(X[!excl, , drop = FALSE], cnt[!excl], family = poisson()))
  list(expected = as.vector(exp(X %*% f$coefficients)), aic = f$aic)
}
choose_df <- function(cnt, grid, dfs = 4:12) {
  aic <- sapply(dfs, function(k) fit_spline(cnt, grid, k)$aic)
  list(df = dfs[which.min(aic)], table = data.table(df = dfs, aic = aic))
}
# Kernel density estimate on bin counts, with reflection at 1.0 (sensitivity analysis).
expected_kde <- function(cnt, grid, bw = 0.02) {
  w <- c(cnt, cnt) / (2 * sum(cnt))
  d <- suppressWarnings(density(c(grid$mid, 2 - grid$mid), weights = w, bw = bw, from = 0.5, to = 1, n = 2001))
  cdf <- approxfun(d$x, cumsum(d$y) / sum(d$y), rule = 2)
  width <- 2 * (grid$mid[1] - grid$lo[1])
  p <- cdf(pmin(grid$lo + width, 1)) - cdf(grid$lo)
  sum(cnt) * p / sum(p)
}
# Expected counts for the bins around centre c0 under a given model.
expected_at <- function(cnt, grid, c0, model = MODEL_PRIMARY, excl = grid$excl) {
  switch(model$type,
         local  = local_expected(cnt, grid, c0, model$h, model$deg, excl),
         spline = fit_spline(cnt, grid, model$df, excl)$expected,
         kde    = expected_kde(cnt, grid))
}

# All ratios from one vector of bin counts.
er_stats <- function(cnt, grid, model = MODEL_PRIMARY, excl = grid$excl) {
  out <- c(); acc <- list()
  for (t in c(THR, PLA)) {
    e <- expected_at(cnt, grid, t, model, excl); a <- sel_above(grid, t); b <- sel_below(grid, t)
    acc[[as.character(t)]] <- c(oa = sum(cnt[a]), ea = sum(e[a]), ob = sum(cnt[b]), eb = sum(e[b]))
  }
  pre <- function(t) if (t %in% PLA) "placebo_" else ""
  for (t in c(THR, PLA)) { x <- acc[[as.character(t)]]
    out[sprintf("%sexcess_%.2f", pre(t), t)]  <- x["oa"] / x["ea"]
    out[sprintf("%sdeficit_%.2f", pre(t), t)] <- x["ob"] / x["eb"] }
  pool <- function(ts, o, e) sum(sapply(ts, function(t) acc[[as.character(t)]][o])) / sum(sapply(ts, function(t) acc[[as.character(t)]][e]))
  out["excess_pooled"]  <- pool(THR, "oa", "ea"); out["deficit_pooled"] <- pool(THR, "ob", "eb")
  out["placebo_excess_pooled"]  <- pool(PLA, "oa", "ea"); out["placebo_deficit_pooled"] <- pool(PLA, "ob", "eb")
  out[c(sprintf("excess_%.2f", THR), sprintf("deficit_%.2f", THR), "excess_pooled", "deficit_pooled",
        sprintf("placebo_excess_%.2f", PLA), sprintf("placebo_deficit_%.2f", PLA), "placebo_excess_pooled", "placebo_deficit_pooled")]
}
# Expected curve for display: each bin takes the fit of the nearest threshold (within +/-0.05).
display_curve <- function(cnt, grid, model = MODEL_PRIMARY) {
  e <- rep(NA_real_, nrow(grid))
  for (t in THR) { k <- grid$lo >= t - 0.05 - 1e-9 & grid$lo < t + 0.05 - 1e-9; e[k] <- expected_at(cnt, grid, t, model)[k] }
  e
}

# ---- cluster bootstrap -------------------------------------------------------
# Abstracts are the resampling unit. Each group is an abstracts x bins count matrix
# over the SAME abstracts, so one resample keeps the pairing between groups.
abs_matrix <- function(d, grid, ids, width = 0.01) {
  i <- match(d$pmid, ids); j <- match(bin_id(d$value, width), grid$id)
  ok <- !is.na(i) & !is.na(j)
  sparseMatrix(i = i[ok], j = j[ok], x = 1, dims = c(length(ids), nrow(grid)))
}
# groups: named list of data.tables (subsets of one corpus); fn: list of count vectors -> named numeric
cluster_boot <- function(groups, grid, fn, B = B_BOOT, seed = SEED, width = 0.01) {
  ids <- unique(unlist(lapply(groups, function(g) g$pmid)))
  Ms <- lapply(groups, abs_matrix, grid = grid, ids = ids, width = width)
  est <- fn(lapply(Ms, function(M) as.vector(colSums(M))))
  set.seed(seed)
  n <- length(ids)
  reps <- t(vapply(seq_len(B), function(b) {
    w <- tabulate(sample.int(n, n, TRUE), n)
    fn(lapply(Ms, function(M) as.vector(crossprod(M, w))))
  }, est))
  if (length(est) == 1) reps <- matrix(reps, ncol = 1, dimnames = list(NULL, names(est)))
  list(est = est, reps = reps)
}
ci_table <- function(bt, label = NULL) {
  q <- apply(bt$reps, 2, quantile, c(.025, .975), na.rm = TRUE)
  out <- data.table(stat = names(bt$est), estimate = bt$est, lo = q[1, ], hi = q[2, ])
  if (!is.null(label)) out <- cbind(group = label, out)
  out
}
# Two independent corpora: combine replicate matrices column-wise by ratio.
ratio_ci <- function(bt_num, bt_den, label) {
  est <- bt_num$est / bt_den$est; reps <- bt_num$reps / bt_den$reps
  ci_table(list(est = est, reps = reps), label)
}

# ---- caliper test ------------------------------------------------------------
# Values just above vs just below each threshold; the null proportion comes from the
# expected counts, so it allows for the local slope of the distribution.
caliper <- function(cnt, grid, model = MODEL_PRIMARY, deltas = c(0.01, 0.02)) {
  rbindlist(lapply(THR, function(t) { expected <- expected_at(cnt, grid, t, model)
    rbindlist(lapply(deltas, function(dl) {
    a <- grid$lo >= t - 1e-9 & grid$lo < t + dl - 1e-9
    b <- grid$lo >= t - dl - 1e-9 & grid$lo < t - 1e-9
    na <- sum(cnt[a]); nb <- sum(cnt[b]); p0 <- sum(expected[a]) / sum(expected[a | b])
    bt <- binom.test(na, na + nb, p0)
    data.table(threshold = t, delta = dl, n_above = na, n_below = nb, prop_above = na / (na + nb),
               null_prop = p0, lo = bt$conf.int[1], hi = bt$conf.int[2], p = bt$p.value)
  })) }))
}

fmt_ci <- function(e, l, h, d = 2) sprintf(paste0("%.", d, "f (%.", d, "f, %.", d, "f)"), e, l, h)

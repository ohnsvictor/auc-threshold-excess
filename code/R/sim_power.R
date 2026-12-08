# Validity and power of the primary analysis, by simulation (no real data).
# For each size of planted excess: mean pooled excess ratio, and how often the
# lower 95% bootstrap bound exceeds 1 (hack = 0 gives the false-positive rate).
# Rscript sim_power.R [reps] [boot]
.dir <- dirname(sub("--file=", "", grep("--file=", commandArgs(FALSE), value = TRUE)[1]))
source(file.path(.dir, "functions.R")); source(file.path(.dir, "sim_data.R"))
a <- commandArgs(TRUE); REPS <- if (length(a)) as.integer(a[1]) else 200; BB <- if (length(a) > 1) as.integer(a[2]) else 500
grid <- make_grid()
wide <- Reduce(`|`, lapply(c(THR, PLA), function(t) grid$lo >= t - 0.02 - 1e-9 & grid$lo < t + 0.02 - 1e-9))
models <- list(local = MODEL_PRIMARY, local_wide = list(type = "local", h = 0.08, deg = 2), spline = NULL)
one <- function(hack, r) {
  d <- analysis_set(sim_corpus(23000, "ai", hack, seed = 1000 + r))
  models$spline <- list(type = "spline", df = choose_df(count_vec(d$value, grid), grid)$df)
  rbindlist(lapply(names(models), function(mn) rbindlist(lapply(c("all", "external"), function(g) {
    dd <- if (g == "all") d else d[context == "external" & context_source == "sentence"]
    f <- function(cl) er_stats(cl[[1]], grid, models[[mn]], excl = if (mn == "local_wide") wide else grid$excl)[c("excess_pooled", "placebo_excess_pooled")]
    bt <- cluster_boot(list(dd), grid, f, B = BB, seed = r); q <- apply(bt$reps, 2, quantile, .025)
    data.table(model = mn, hack = hack, rep = r, group = g, n = nrow(dd), er = bt$est[1], sig = q[1] > 1,
               placebo = bt$est[2], placebo_sig = q[2] > 1)
  }))))
}
jobs <- CJ(h = c(0, 0.25, 0.5, 1), r = seq_len(REPS))
res <- rbindlist(parallel::mclapply(seq_len(nrow(jobs)), function(i) one(jobs$h[i], jobs$r[i]), mc.cores = max(1, parallel::detectCores() - 2)))
sm <- res[, .(reps = .N, values = round(mean(n)), mean_excess_ratio = mean(er), power = mean(sig),
              mean_placebo_ratio = mean(placebo), placebo_positive = mean(placebo_sig)), by = .(model, hack, group)]
root <- normalizePath(file.path(.dir, "..", "..")); dir.create(file.path(root, "Resultados", "sim"), recursive = TRUE, showWarnings = FALSE)
fwrite(res, file.path(root, "Resultados", "sim", "power_replicates.csv")); fwrite(sm, file.path(root, "Resultados", "sim", "power_summary.csv"))
options(width = 200); print(sm, digits = 3)

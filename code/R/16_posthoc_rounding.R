# POST HOC (written after the results were seen): can rounding explain the deficit below the thresholds?
# Among values printed with exactly three decimals, rounding up to two decimals would remove values
# from the upper half of the bin just below a threshold (for example, 0.795 to 0.799 printed as 0.80).
#   (1) share of values in the upper half of each 0.01 bin, with the bins just below the thresholds
#       compared with the other bins from 0.60 to 0.95 (cluster bootstrap of abstracts);
#   (2) counts in intervals of 0.005 around each threshold.
# Rscript 16_posthoc_rounding.R sim|real
.dir <- dirname(sub("--file=", "", grep("--file=", commandArgs(FALSE), value = TRUE)[1]))
source(file.path(.dir, "functions.R"))
cfg <- get_mode(); out <- file.path(cfg$out, "exploratory"); dir.create(out, recursive = TRUE, showWarnings = FALSE)

prep <- function(corpus) {
  d <- read_values(cfg, corpus); d <- d[metric == "roc" & decimals == 3 & value >= 0.50 & value <= 0.999]
  d[, k := as.integer(round(value * 1000))][, bin := k %/% 10L][, upper := (k %% 10L) >= 5L]
  d[]
}
BELOW <- c(69L, 79L, 89L); THRB <- c(69L, 70L, 79L, 80L, 89L, 90L); RANGE <- 60:95

share_stats <- function(d) {
  g <- d[bin %in% RANGE, .(p = mean(upper)), by = bin]
  other <- mean(g[!bin %in% THRB]$p)
  s <- setNames(g$p[match(BELOW, g$bin)], paste0("share_", BELOW))
  c(s, other = other, setNames(s - other, paste0("diff_", BELOW)))
}
boot_share <- function(d, label, B = 1000, seed = SEED + 16) {
  est <- share_stats(d); ids <- unique(d$pmid); rows_by <- split(seq_len(nrow(d)), d$pmid)   # 'idx' is a column name
  set.seed(seed)
  reps <- t(vapply(seq_len(B), function(b) { r <- unlist(rows_by[sample(ids, length(ids), TRUE)], use.names = FALSE); share_stats(d[r]) }, est))
  q <- apply(reps, 2, quantile, c(.025, .975), na.rm = TRUE)
  n <- d[, .N, by = bin]
  data.table(group = label, stat = names(est), estimate = est, lo = q[1, ], hi = q[2, ],
             values = c(n$N[match(BELOW, n$bin)], NA, n$N[match(BELOW, n$bin)]))
}
half_counts <- function(d, label) rbindlist(lapply(c(700L, 800L, 900L), function(t) {
  lo <- t + seq(-20L, 15L, 5L)
  data.table(group = label, threshold = t / 1000, lower = lo / 1000, upper = (lo + 5L) / 1000,
             side = fifelse(lo < t, "below", "above"), values = vapply(lo, function(a) d[k >= a & k < a + 5L, .N], 1L))
}))

ai <- prep("ai"); ct <- prep("ctrl")
fwrite(rbind(boot_share(ai, "Imaging AI"), boot_share(ct, "Control")), file.path(out, "rounding_upper_half.csv"))
fwrite(rbind(half_counts(ai, "Imaging AI"), half_counts(ct, "Control")), file.path(out, "rounding_half_bin_counts.csv"))
cat("written: rounding_upper_half.csv, rounding_half_bin_counts.csv\n")

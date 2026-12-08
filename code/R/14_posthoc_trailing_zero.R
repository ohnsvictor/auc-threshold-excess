source("functions.R"); options(width = 200)
cfg <- list(data = "../../Dados/analysis"); raw <- read_values(cfg, "ai"); grid <- make_grid()
roc <- raw[metric == "roc" & value >= 0.5 & value <= 0.999]
cat("== raw counts per bin, by decimals (no model) ==\n")
for (t in c(70, 80, 90)) { b <- (t - 4):(t + 4)
  m <- rbind(dec2 = count_vec(roc[decimals == 2]$value, grid)[match(b, grid$id)], dec3 = count_vec(roc[decimals >= 3]$value, grid)[match(b, grid$id)])
  colnames(m) <- sprintf("0.%d", b); print(m) }
cat("== one-decimal values (excluded by protocol), count by value ==\n"); print(roc[decimals == 1, .N, by = value][order(value)])
cat("== last digit of 2-decimal values (digit preference) ==\n"); print(round(prop.table(table(round(roc[decimals == 2]$value * 100) %% 10)), 3))
cat("== last digit of 3-decimal values ==\n"); print(round(prop.table(table(round(roc[decimals == 3]$value * 1000) %% 10)), 3))
f <- function(d, lab) { bt <- cluster_boot(list(d), grid, function(cl) er_stats(cl[[1]], grid)[c("excess_0.70","excess_0.80","excess_0.90","excess_pooled","deficit_pooled","placebo_excess_pooled")], B = 1000)
  x <- ci_table(bt); cat(lab, "n =", nrow(d), "\n"); print(x[, .(stat, ci = sprintf("%.2f (%.2f, %.2f)", estimate, lo, hi))])
  OUT[[lab]] <<- cbind(analysis = lab, values = nrow(d), abstracts = uniqueN(d$pmid), x) }
OUT <- list()
f(roc[decimals >= 1], "Imaging AI, including one-decimal values")
f(roc[decimals >= 3], "Imaging AI, three or more decimals")
ctrl <- read_values(cfg, "ctrl"); cr <- ctrl[metric == "roc" & value >= 0.5 & value <= 0.999]
f(cr[decimals >= 3], "Control, three or more decimals"); f(cr[decimals >= 1], "Control, including one-decimal values")
fwrite(rbindlist(OUT), "../../Resultados/final/exploratory/posthoc_one_decimal.csv")

# Table 1: characteristics of the two corpora (abstracts and values in the analysis set).
# Rscript 09_table1.R sim|real
.dir <- dirname(sub("--file=", "", grep("--file=", commandArgs(FALSE), value = TRUE)[1]))
source(file.path(.dir, "functions.R"))
cfg <- get_mode(); dir.create(cfg$out, recursive = TRUE, showWarnings = FALSE)
pct <- function(k, n) sprintf("%s (%.1f)", format(k, big.mark = ","), 100 * k / n)
one <- function(corpus) {
  d <- analysis_set(read_values(cfg, corpus)); a <- unique(d, by = "pmid"); nA <- nrow(a); nV <- nrow(d)
  cat_rows <- function(x, col, label, n) { t <- x[, .N, by = c(col)][order(-N)]
    data.table(section = label, level = as.character(t[[col]]), value = pct(t$N, n)) }
  rbind(
    data.table(section = "No. of abstracts", level = "", value = format(nA, big.mark = ",")),
    data.table(section = "No. of AUC values", level = "", value = format(nV, big.mark = ",")),
    data.table(section = "AUC values per abstract, median (IQR)", level = "",
               value = d[, .N, by = pmid][, sprintf("%g (%g-%g)", median(N), quantile(N, .25), quantile(N, .75))]),
    cat_rows(a, "period", "Publication period, abstracts", nA)[order(level)],
    cat_rows(a, "area", "Clinical area, abstracts", nA), cat_rows(a, "modality", "Modality, abstracts", nA),
    cat_rows(a, "method", "Method, abstracts", nA), cat_rows(a, "region", "Region of first author, abstracts", nA),
    cat_rows(a, "radiology_journal", "Radiology journal, abstracts", nA), cat_rows(a, "reports_ci", "Reports a CI, abstracts", nA),
    data.table(section = "No. of patients, median (IQR)", level = "",
               value = a[!is.na(n_patients), sprintf("%s (%s-%s)", format(median(n_patients), big.mark = ","), format(quantile(n_patients, .25), big.mark = ","), format(quantile(n_patients, .75), big.mark = ","))]),
    cat_rows(d, "context_sentence", "Validation context, values", nV), cat_rows(d, "role", "Role, values", nV),
    data.table(section = "Decimals, values", level = c("2", "3 or more"), value = c(pct(d[decimals == 2, .N], nV), pct(d[decimals >= 3, .N], nV))))
}
t1 <- merge(one("ai")[, i := .I], one("ctrl"), by = c("section", "level"), all = TRUE, suffixes = c("_ai", "_ctrl"))[order(i)][, i := NULL]
setnames(t1, c("Characteristic", "Level", "Imaging AI", "Imaging without AI (control)"))
fwrite(t1, file.path(cfg$out, "Table1.csv")); cat("[", cfg$mode, "] Table 1:", nrow(t1), "rows\n")

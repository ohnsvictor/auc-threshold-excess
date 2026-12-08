# Simulated data with the same columns as the real analysis files.
# Used to test the analysis code and to estimate power BEFORE the protocol was deposited,
# so that no real AUC distribution is seen. Nothing here uses real values.
#
# Rscript sim_data.R [hack]     hack = scale of the planted excess (1 = default, 0 = null)
suppressPackageStartupMessages(library(data.table))

sim_corpus <- function(n_abs, corpus, hack = 1, seed = 1) {
  set.seed(seed)
  areas <- c("neuro", "thoracic", "abdominal", "breast", "musculoskeletal", "cardiovascular",
             "head_neck", "gynecologic_obstetric", "genitourinary", "other")
  mods <- c("MRI", "CT", "multiple", "ultrasound", "unspecified", "radiography", "mammography", "PET_nuclear")
  nj <- 400; jw <- 1 / (1:nj)^0.9
  journals <- data.table(journal = sprintf("J%03d", 1:nj), radiology_journal = runif(nj) < 0.3,
                         mass_retraction_journal = (1:nj) %in% sample(nj, 5), j_eff = rnorm(nj, 0, 0.15))
  a <- data.table(pmid = sprintf("%s%07d", if (corpus == "ai") "9" else "8", 1:n_abs))
  a[, year := sample(2012:2026, .N, TRUE, prob = if (corpus == "ai") (1:15)^2.2 else rep(1, 15))]
  a[, journal := sample(journals$journal, .N, TRUE, prob = jw)]
  a <- merge(a, journals, by = "journal")
  a[, area := sample(areas, .N, TRUE)][, modality := sample(mods, .N, TRUE, prob = c(30, 30, 12, 12, 7, 6, 2, 1))]
  a[, method := if (corpus == "ai") sample(c("deep_learning", "radiomics", "classical_ml"), .N, TRUE, prob = c(.42, .37, .21)) else "none"]
  a[, region := sample(c("East Asia", "Europe", "North America", "Other"), .N, TRUE, prob = c(.5, .2, .18, .12))]
  a[, n_patients := round(10^rnorm(.N, 2.4, 0.5))][runif(.N) < 0.4, n_patients := NA]
  a[, reports_ci := runif(.N) < 0.3][, retracted := runif(.N) < 0.002]
  a[, citation_count := rnbinom(.N, mu = pmax(1, (2027 - year)) * 4, size = 0.8)]
  a[, rcr := round(rlnorm(.N, 0, 0.9), 2)]
  # latent abstract quality, with a planted small-study effect
  ln <- fifelse(is.na(a$n_patients), 2.4, log10(a$n_patients))
  a[, mu := rnorm(.N, 0.85, 0.8) + j_eff - 0.35 * (ln - 2.4)]
  a[, k := 1 + rpois(.N, 2.3)]

  v <- a[rep(seq_len(.N), k)]
  v[, idx := seq_len(.N), by = pmid]
  v[, context := sample(c("training", "internal", "external", "unspecified"), .N, TRUE, prob = c(.15, .35, .15, .35))]
  v[, context_source := fifelse(context == "unspecified" | runif(.N) < 0.85, "sentence", "abstract")]
  v[, role := sample(c("proposed", "combined", "comparator"), .N, TRUE, prob = c(.83, .09, .08))]
  v[, metric := fifelse(runif(.N) < 0.06, "cindex", "roc")]
  v[, range_endpoint := runif(.N) < 0.03]
  x <- v$mu + rnorm(nrow(v), 0, 0.45) - 0.25 * (v$context == "external") + 0.3 * (v$context == "training") -
    0.4 * (v$role == "comparator")
  val <- 0.5 + 0.5 * plogis(x)
  # planted behaviour: a value just below a threshold is moved just above it
  p_move <- hack * fcase(v$context %in% c("training", "internal"), 0.20, v$context == "external", 0.04, default = 0.12) *
    (if (corpus == "ai") 1 else 0.4)
  for (t in c(0.70, 0.80, 0.90)) {
    m <- val >= t - 0.02 & val < t & runif(length(val)) < p_move
    val[m] <- t + runif(sum(m), 0, 0.01)
  }
  v[, decimals := sample(1:3, .N, TRUE, prob = c(.05, .57, .38))]
  v[, value := round(val, decimals)]
  v[, c("mu", "k", "j_eff") := NULL]
  v[, corpus := corpus]
  v[]
}

if (sys.nframe() == 0) {
  a <- commandArgs(TRUE); hack <- if (length(a)) as.numeric(a[1]) else 1
  root <- normalizePath(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(FALSE), value = TRUE)[1])), "..", ".."))
  out <- file.path(root, "Dados", "sim"); dir.create(out, showWarnings = FALSE)
  fwrite(sim_corpus(23000, "ai", hack, 11), file.path(out, "values_ai.csv.gz"))
  fwrite(sim_corpus(43000, "ctrl", hack, 12), file.path(out, "values_ctrl.csv.gz"))
  writeLines(sprintf("Simulated data, hack scale = %s. Not real.", hack), file.path(out, "README.txt"))
  cat("simulated data written to", out, "\n")
}

# Run from this directory with Rscript --vanilla generate.R.
for (flag in c("Y", "N")) {
  adae <- data.frame(
    USUBJID = "PRIVATE_ID",
    TRTEMFL = structure(flag, label = "Treatment Emergent Analysis Flag"),
    AEDECOD = "PRIVATE_TERM",
    AESEQ = 1L,
    stringsAsFactors = FALSE
  )
  adsl <- data.frame(USUBJID = "PRIVATE_ID", SAFFL = flag, stringsAsFactors = FALSE)
  saveRDS(adae, paste0("adae-", flag, ".rds"), compress = FALSE, version = 3)
  saveRDS(adsl, paste0("adsl-", flag, ".rds"), compress = FALSE, version = 3)
}
names(adsl)[2] <- "NEWFL"
saveRDS(adsl, "adsl-renamed.rds", compress = FALSE, version = 3)

for (unit in c("secs", "mins")) {
  adpc <- data.frame(USUBJID = "PRIVATE_ID", ATM = 3600, stringsAsFactors = FALSE)
  attr(adpc$ATM, "units") <- unit
  class(adpc$ATM) <- c("hms", "difftime")
  saveRDS(adpc, paste0("adpc-", unit, ".rds"), compress = FALSE, version = 3)
}

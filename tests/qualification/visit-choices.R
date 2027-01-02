# Worked example for trusted execution only. These are reporting rules for
# the tutorial, not a study definition, planned schedule or permission to send.
visit_choices <- function(adlb, required) {
  fields <- c("PARAMCD", "AVISIT", "AVISITN")
  stopifnot(is.data.frame(adlb), !anyDuplicated(names(adlb)),
            all(fields %in% names(adlb)),
            is.character(required), !anyNA(required), all(nzchar(required)),
            !anyDuplicated(required))
  code <- adlb[["PARAMCD"]]
  visit <- adlb[["AVISIT"]]
  number <- adlb[["AVISITN"]]
  text <- function(x) is.character(x) || is.factor(x)
  stopifnot(text(code), text(visit), is.numeric(number))
  code <- as.character(code)
  visit <- as.character(visit)
  keep <- !is.na(code) & nzchar(code) & !is.na(visit) & nzchar(visit) & !is.na(number)
  stopifnot(all(is.finite(number[keep])))
  observed <- unique(data.frame(
    code = code[keep], visit = visit[keep], number = number[keep],
    stringsAsFactors = FALSE
  ))
  optional <- sort(setdiff(observed$code, required), method = "radix")
  sections <- c(required, optional)
  result <- lapply(sections, function(key) {
    x <- observed[observed$code == key, c("visit", "number"), drop = FALSE]
    x <- x[order(x$number, x$visit, method = "radix"), , drop = FALSE]
    rownames(x) <- NULL
    x
  })
  names(result) <- sections
  result
}

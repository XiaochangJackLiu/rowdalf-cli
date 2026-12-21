# Inputs are pinned by tests/pharmaverse.py before loading. Preserve the object
# and its attributes, including labels, factor levels and temporal classes.
for (file in list.files(pattern = "[.]rda$")) {
  env <- new.env(parent = emptyenv())
  key <- load(file, envir = env)
  stopifnot(length(key) == 1L)
  data <- env[[key]]
  stopifnot(is.data.frame(data))
  stem <- sub("[.]rda$", "", file)
  target <- paste0(stem, ".rds")
  saveRDS(data, target, version = 3)
  stopifnot(identical(data, readRDS(target)))
  type <- function(x) {
    if (inherits(x, "Date")) return("date")
    if (inherits(x, "POSIXct")) return("datetime")
    if (inherits(x, "hms")) return("time")
    if (is.factor(x)) return("factor")
    switch(typeof(x), character = "string", double = "number",
           integer = "integer", logical = "boolean", stop("Unsupported type"))
  }
  writeLines(paste(names(data), vapply(data, type, ""), sep = "="),
             paste0(stem, ".txt"))
  rm(data, env)
}

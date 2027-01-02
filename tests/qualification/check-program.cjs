// Trusted execution on generated public practice RDS only. No agent code.
const assert = require("node:assert/strict");
const { createHash } = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const { WebR } = require("webr");

async function check(work) {
  const manifest = JSON.parse(fs.readFileSync(path.join(work, "manifest.json")));
  const r = new WebR();
  await r.init();
  try {
    for (const name of ["lesson", "lesson_twin", "changed", "changed_twin"]) {
      const relative = name + "/adlb.rds";
      const bytes = fs.readFileSync(path.join(work, manifest.fixture_root, relative));
      assert.equal(createHash("sha256").update(bytes).digest("hex"), manifest.inputs[relative]);
      await r.FS.writeFile(name + ".rds", bytes);
    }
    await r.evalRVoid(fs.readFileSync(path.join(__dirname, "visit-choices.R"), "utf8"));
    await r.evalRVoid(`
      run <- function(file) visit_choices(readRDS(file), c("ALT", "AST"))
      a <- run("lesson.rds")
      b <- run("changed.rds")
      stopifnot(
        identical(a, run("lesson_twin.rds")), identical(b, run("changed_twin.rds")),
        identical(names(a), c("ALT", "AST", "ZX")), identical(names(a), names(b)),
        nrow(a$AST) == 0L, nrow(b$AST) == 0L,
        identical(a$ALT$visit, c("Week 2", "Week 10")), identical(a$ALT$number, c(2L, 10L)),
        identical(b$ALT$visit, c("Week 4", "Week 10")), identical(b$ALT$number, c(4L, 10L)),
        identical(a$ZX$visit, "Week 4"), identical(a$ZX$number, 4L),
        identical(b$ZX$visit, "Week 2"), identical(b$ZX$number, 2L)
      )
      # Mandatory test codes control section order and retention, never visit membership.
      for (file in c("lesson.rds", "lesson_twin.rds", "changed.rds", "changed_twin.rds")) {
        data <- readRDS(file)
        original <- run(file)
        revised <- visit_choices(data, "ZX")
        stopifnot(
          identical(names(revised), c("ZX", "ALT")),
          identical(revised, original[c("ZX", "ALT")]),
          identical(visit_choices(data, c("AST", "ZX")), original[c("AST", "ZX", "ALT")])
        )
      }
      x <- data.frame(PARAMCD = c("01","01","01","01","1","x","y","",NA),
                      AVISIT = c("B","A","B","C","D",NA,"E","F","G"),
                      AVISITN = c(2,2,2,10,1,4,NA,6,7))
      out <- visit_choices(x, c("missing", "01"))
      stopifnot(identical(names(out), c("missing", "01", "1")), nrow(out$missing) == 0,
                identical(out[["01"]]$visit, c("A","B","C")),
                identical(out[["1"]]$visit, "D"),
                identical(names(visit_choices(x[FALSE, ], "empty")), "empty"),
                inherits(try(visit_choices(x, c("1","1")), silent=TRUE), "try-error"),
                inherits(try(visit_choices(x[-3], "1"), silent=TRUE), "try-error"))
      x$AVISITN <- as.character(x$AVISITN)
      stopifnot(inherits(try(visit_choices(x, "1"), silent=TRUE), "try-error"))
    `);
    console.log("Trusted R exercise passed on four RDS files with changed section requirements, missing values, ties and invalid inputs.");
  } finally {
    r.close();
  }
}
check(process.argv[2]).catch(() => {
  console.error("Trusted tutorial program check failed.");
  process.exitCode = 1;
});

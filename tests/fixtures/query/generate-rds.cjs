// Run with Node and webR 0.6.1. Only the two checked-in synthetic documents
// are inputs. Store character codes as factors to exercise level decoding.
const fs = require("node:fs");
const path = require("node:path");
const { WebR } = require("webr");

async function generate() {
  const r = new WebR();
  await r.init();
  try {
    for (const stem of ["adlb", "adae"]) {
      const input = JSON.parse(fs.readFileSync(path.join(__dirname, stem + ".json")));
      const fields = input.columns.map(({name, dataType}, index) => {
        if (!/^[A-Z][A-Z0-9]*$/.test(name)) throw new Error("unexpected variable");
        const cells = input.rows.map(row => JSON.stringify(row[index]));
        const values = "c(" + cells.join(",") + ")";
        const kind = {string: "as.character", integer: "as.integer", double: "as.double"}[dataType];
        const convert = name === "PARAMCD" ? "factor" : kind;
        return name + "=" + convert + "(" + values + ")";
      });
      await r.evalRVoid("saveRDS(data.frame(" + fields.join(",") +
        "), 'out.rds', compress=FALSE, version=3)");
      fs.writeFileSync(path.join(__dirname, stem + ".rds"), await r.FS.readFile("out.rds"));
    }
  } finally {
    r.close();
  }
}

generate().catch(error => { console.error(error); process.exitCode = 1; });

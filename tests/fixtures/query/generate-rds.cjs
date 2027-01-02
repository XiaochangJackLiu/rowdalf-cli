// Run with Node and webR 0.6.1 on the synthetic qualification documents.
// Store character codes as factors to exercise level decoding.
const fs = require("node:fs");
const path = require("node:path");
const { WebR } = require("webr");

async function generate() {
  const r = new WebR();
  await r.init();
  try {
    const sources = process.argv.length > 2 ? process.argv.slice(2) :
      ["adlb", "adae", "missing/adlb"].map(stem => path.join(__dirname, stem + ".json"));
    for (const source of sources) {
      if (!source.endsWith(".json")) throw new Error("expected synthetic Dataset-JSON");
      const input = JSON.parse(fs.readFileSync(source));
      const fields = input.columns.map(({name, dataType}, index) => {
        if (!/^[A-Z][A-Z0-9]*$/.test(name)) throw new Error("unexpected variable");
        const cells = input.rows.map(row => row[index] === null ? "NA" : JSON.stringify(row[index]));
        const values = "c(" + cells.join(",") + ")";
        const kind = {string: "as.character", integer: "as.integer", double: "as.double"}[dataType];
        const convert = name === "PARAMCD" ? "factor" : kind;
        return name + "=" + convert + "(" + values + ")";
      });
      await r.evalRVoid("saveRDS(data.frame(" + fields.join(",") +
        "), 'out.rds', compress=FALSE, version=3)");
      fs.writeFileSync(source.slice(0, -5) + ".rds", await r.FS.readFile("out.rds"));
    }
  } finally {
    r.close();
  }
}

generate().catch(error => { console.error(error); process.exitCode = 1; });

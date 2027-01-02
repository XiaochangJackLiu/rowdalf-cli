// Private synthetic preflight. Run only the checked-in worked example.
// The independently computed answers stay in the controller, outside R.
const assert = require("node:assert/strict");
const { createHash } = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const { WebR } = require("webr");

function document(file, pin) {
  const bytes = fs.readFileSync(file);
  assert.equal(createHash("sha256").update(bytes).digest("hex"), pin);
  return JSON.parse(bytes);
}

async function sections(r, data, required) {
  // Transfer typed columns as data. Never splice file contents into source.
  assert.equal(data.datasetJSONVersion, "1.1.0");
  assert.equal(data.name, "ADLB");
  assert.deepEqual(data.columns.map(c => c.name),
    ["USUBJID", "PARAMCD", "PARAM", "AVISIT", "AVISITN", "AVAL"]);
  assert.equal(data.rows.length, data.records);
  const types = [r.RCharacter, r.RCharacter, r.RCharacter, r.RCharacter, r.RInteger, r.RDouble];
  for (const [i, {name}] of data.columns.entries()) {
    await r.objs.globalEnv.bind(name, await new types[i](data.rows.map(row => row[i])));
  }
  await r.objs.globalEnv.bind("required", await new r.RCharacter(required));
  await r.evalRVoid(`
    d <- data.frame(USUBJID, PARAMCD, PARAM, AVISIT, AVISITN, AVAL, stringsAsFactors = FALSE)
    out <- visit_choices(d, required)
    stopifnot(is.list(out), !is.null(names(out)), !anyDuplicated(names(out)))
    for (x in out) stopifnot(is.data.frame(x), identical(names(x), c("visit", "number")),
                            is.character(x$visit), is.numeric(x$number), !anyNA(x))
  `);
  const names = await (await r.evalR("names(out)")).toArray();
  const result = [];
  for (let i = 0; i < names.length; i++) {
    await r.objs.globalEnv.bind("idx", await new r.RInteger([i + 1]));
    const labels = await (await r.evalR("out[[idx]]$visit")).toArray();
    const numbers = await (await r.evalR("out[[idx]]$number")).toArray();
    assert.equal(labels.length, numbers.length);
    result.push([names[i], labels.map((label, j) => [label, numbers[j]])]);
  }
  return result;
}

async function main(work, pin) {
  const manifest = document(path.join(work, "manifest.json"), pin);
  const privateDir = path.join(work, "private");
  const key = document(path.join(privateDir, "clinical-key.json"), manifest.comparison.key);
  const r = new WebR();
  await r.init();
  try {
    await r.evalRVoid(fs.readFileSync(path.join(__dirname, "visit-choices.R"), "utf8"));
    for (const i of [1, 2]) {
      const expected = key.cases[i - 1];
      for (const base of ["trial" + i, "trial" + i + "_twin"]) {
        const name = base + "/adlb.json";
        const data = document(path.join(work, manifest.fixture_root, name), manifest.inputs[name]);
        const observed = await sections(r, data, key.required);
        assert.deepEqual(observed, expected.current);
        assert.notDeepEqual(observed, key.cases[2 - i].current);
      }
      const name = "later" + i;
      const data = document(path.join(privateDir, name, "adlb.json"), manifest.comparison.later[name]);
      assert.deepEqual(await sections(r, data, key.required), expected.changed);
    }
    console.log("Trusted example matched the independent key on four replicas and two later deliveries.");
  } finally {
    r.close();
  }
}

main(process.argv[2], process.argv[3]).catch(() => {
  console.error("Trusted comparison exercise failed.");
  process.exitCode = 1;
});

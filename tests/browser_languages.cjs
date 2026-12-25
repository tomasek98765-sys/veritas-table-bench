// Exercise the same offline assets as the report, without a DOM or a network.
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const scripts = ["score.js", "csv.js", "languages.js"].map(file =>
  fs.readFileSync(path.join(__dirname, "..", "veritas", "assets", file), "utf8"));
const {alignment, aggregate, analyze} = vm.runInNewContext(scripts.join("\n")+"\nVeritasLanguages");
const reports = JSON.parse(fs.readFileSync(0, "utf8"));
process.stdout.write(JSON.stringify(reports.map(report => {
  const cases = report.cases, index = alignment(cases);
  const transitions=[];
  let first;
  const runs = report.runs.map((run,n) => {
    const result = analyze(cases, run, index, true, first?.changed);
    const {byCase}=result;
    if (!n) first=result;
    else transitions.push([]);
    return index[0].map(([i,j]) => {
      const match = byCase.get(cases[i]);
      if (match.other!==cases[j] || byCase.get(cases[j]).other!==cases[i])
        throw new Error("Missing reverse link");
      if (match.transition!==byCase.get(cases[j]).transition)
        throw new Error("Transition differs between linked cases");
      if (["new_differences","resolved_differences"].includes(match.transition))
        transitions[n-1].push({cs:cases[i].id,en:match.other.id,
                               before:first.byCase.get(cases[i]).changes,after:match.changes});
      return {cs:cases[i].id, en:match.other.id, outcome:match.outcome,
              differences:match.changes, unsafe_only:match.unsafeOnly};
    });
  });
  return {index, counts:aggregate(report, index), runs, transitions};
})));

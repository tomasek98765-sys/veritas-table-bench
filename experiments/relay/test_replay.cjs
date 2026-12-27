(async()=>{
  const assert=require("node:assert/strict");
  let count=0;
  for(const lang of ["cs","en"]) {
    const view=await GuideRelay.rebuild(lang),before=RelayData.languages[lang];
    const expected=rows.filter(r=>r.language===lang);
    assert.equal(expected.length,48);
    assert.equal(view.result.cases.length,48);
    for(const [i,row] of view.result.cases.entries()) {
      const current=expected[i];
      assert.deepEqual([row.source,row.entry.id,row.entry.variant,row.entry.echo,row.entry.gold.status],
        [current.case,current.id,current.variant,current.echo,current.target]);
      for(const [j,item] of row.items.entries()) {
        const letter=GuideInsights.letters[j];
        const answer=view.state.runs[j].replies[i];
        assert.equal(answer.output,before.outputs[j][i]);
        assert.deepEqual({passed:item.passed,errors:item.errors},current.readers[letter]);
        count++;
      }
    }
    for(const key of ["figures","requests","tests"]) {
      RelayData.languages[lang]={...before,[key]:"f".repeat(64)};
      await assert.rejects(GuideRelay.rebuild(lang));
      RelayData.languages[lang]=before;
    }
    const original=before.outputs[4][47];
    before.outputs[4][47]+=" ";
    await assert.rejects(GuideRelay.rebuild(lang));
    before.outputs[4][47]=original;
  }
  await assert.rejects(GuideRelay.rebuild("de"));
  console.log(count+" replies OK");
})().catch(err=>{console.error(err);process.exitCode=1;});

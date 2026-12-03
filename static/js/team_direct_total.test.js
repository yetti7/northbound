const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
function fixture(rows,direct,query='') {
 const input={value:query,addEventListener(name,fn){this.changed=fn;}};
 const clear={addEventListener(name,fn){this.update=fn;},click(){input.value='';this.update();}};
 const total={textContent:'120',dataset:{teamDirectPoints:String(direct)}};
 const search={querySelector(selector){return selector==='input'?input:clear;}};
 vm.runInNewContext(fs.readFileSync('static/js/team_roster.js','utf8'),{Intl,document:{querySelector(selector){return {'[data-team-total]':total,'[data-participant-search]':search}[selector]||null;},getElementById(){return rows===null?null:{textContent:JSON.stringify(rows)};}}});
 return {input,clear,total};
}
let f=fixture([{names:['Alpha'],pages:60},{names:['Beta'],pages:40}],20);
assert.equal(f.total.textContent,'120');f.input.value='Alpha';f.input.changed();assert.equal(f.total.textContent,'80');f.input.value='absent';f.input.changed();assert.equal(f.total.textContent,'20');f.clear.click();assert.equal(f.total.textContent,'120');
f=fixture([],20);assert.equal(f.total.textContent,'20');
f=fixture(null,20,'private');assert.equal(f.total.textContent,'—');f.clear.click();assert.equal(f.total.textContent,'120');
console.log('3 focused H2 search cases passed: direct component, empty roster, standings-only privacy.');

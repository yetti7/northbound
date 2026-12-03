const assert = require('node:assert/strict');
const fs = require('node:fs'), vm = require('node:vm');
const decision={type:'radio',value:''}, selected={value:''}, reason={dataset:{auditReasonFor:'decision'},hidden:false};
const form={events:{},querySelectorAll:()=>[reason],addEventListener(n,f){this.events[n]=f;},querySelector(s){return s.endsWith(':checked')?selected:decision;}};
vm.runInNewContext(fs.readFileSync(__dirname+'/submission_review.js','utf8'),{document:{querySelector:()=>form}});
assert.equal(reason.hidden,true);
selected.value='rejected';form.events.change();assert.equal(reason.hidden,false);
selected.value='approved';form.events.change();assert.equal(reason.hidden,true);
selected.value='';form.events.change();assert.equal(reason.hidden,true);
console.log('Conditional radio rejection reasons: 4 checks passed.');

reason.dataset.auditReasonValue='approved';
selected.value='';form.events.change();assert.equal(reason.hidden,true);
selected.value='approved';form.events.change();assert.equal(reason.hidden,false);
selected.value='rejected';form.events.change();assert.equal(reason.hidden,true);
console.log('Missing qualification reason visibility: 3 checks passed.');

const {test}=require('node:test');
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const {RosterState}=require('./participant_management.js');
const source=fs.readFileSync('static/js/participant_management.js','utf8');
const initial=[{id:'1',reader:'Alpha',team:'10',teamName:'North',editable:true},
 {id:'2',reader:'Beta',team:'20',teamName:'South',editable:true},{id:'3',reader:'Gamma',team:'',teamName:'',editable:false}];
const names={'10':'North','20':'South','':''};
test('pending changes include all hidden Readers',()=>{const s=new RosterState(initial);s.change(1,'20');s.change(2,'10');assert.equal(s.visible('Gamma','all','reader','asc',names).length,1);assert.deepEqual(s.payload(),[{enrollment:1,team:20},{enrollment:2,team:10}]);});
test('sorting and Team filtering preserve all edits',()=>{const s=new RosterState(initial);s.change(1,'20');assert.equal(s.visible('','10','team','desc',names).length,0);assert.equal(s.visible('','20','reader','asc',names).length,2);assert.equal(s.pending.size,1);});
test('reverting original selection removes dirty state',()=>{const s=new RosterState(initial);s.change(1,'20');s.change(1,'10');assert.deepEqual(s.payload(),[]);});
test('Unassigned uses null and sorts by pending value',()=>{const s=new RosterState(initial);s.change(1,'');assert.deepEqual(s.payload(),[{enrollment:1,team:null}]);assert.deepEqual(s.visible('','','team','asc',names).map(r=>r.id),['1','3']);});
test('read-only rows cannot be changed',()=>{const s=new RosterState(initial);assert.throws(()=>s.change(3,'10'));assert.throws(()=>s.change(99,'10'));});
test('Reader and Team sorts support both directions and stable ties',()=>{const s=new RosterState(initial);for(const field of ['reader','team']){const asc=s.visible('','all',field,'asc',names).map(r=>r.id);assert.deepEqual(s.visible('','all',field,'desc',names).map(r=>r.id),asc.reverse());}});
test('search and Team filter combine with permitted extra text',()=>{const s=new RosterState([{...initial[0],extra:'Discord handle'},initial[1]]);assert.equal(s.visible('HANDLE','10','reader','asc',names).length,1);assert.equal(s.visible('HANDLE','20','reader','asc',names).length,0);});
class Element {
 constructor(dataset={}){this.dataset=dataset;this.listeners={};this.hidden=false;this.disabled=false;this.value='';this.children=[];this.attributes={};}
 addEventListener(name,fn){this.listeners[name]=fn;}
 fire(name,event={}){return this.listeners[name]?.(event);}
 toggleAttribute(name,on){this.attributes[name]=on;}
 setAttribute(name,value){this.attributes[name]=value;}
 appendChild(element){this.children=this.children.filter(child=>child!==element);this.children.push(element);}
 replaceChildren(){this.children=[];}
 scrollIntoView(){}
 closest(){return this;}
}
function fixture() {
 const ids=['[data-search]','[data-team-filter]','[data-visible-count]','[data-empty]','[data-error]','[data-impact]','[data-impact-content]','[data-confirm]','[data-cancel]','[data-tools]','[data-rows]','[name=csrfmiddlewaretoken]'];
 const fields=Object.fromEntries(ids.map(id=>[id,new Element()]));
 fields['[data-team-filter]'].options=[{value:'all',textContent:'All Teams'},{value:'',textContent:'Unassigned'},{value:'10',textContent:'North'},{value:'20',textContent:'South'}];
 fields['[data-team-filter]'].value='all';fields['[name=csrfmiddlewaretoken]'].value='csrf';
 const rows=initial.map(row=>{const node=new Element({id:row.id,reader:row.reader,team:row.team,teamName:row.teamName});node.select=row.editable?new Element():null;node.querySelector=()=>node.select;return node;});
 const buttons=[new Element(),new Element()],counts=[new Element(),new Element()];
 const links=['reader','team'].map(key=>new Element({sortKey:key}));
 const indicators=['reader','team'].map(key=>new Element({sortIndicator:key}));
 const root=new Element({endpoint:'/save/',sort:'reader',direction:'asc'});
 root.querySelector=selector=>fields[selector];root.querySelectorAll=selector=>({'[data-row]':rows,'[data-save]':buttons,'[data-pending-count]':counts,'[data-sort-key]':links,'[data-sort-indicator]':indicators}[selector]||[]);
 const window={document:{},listeners:{},addEventListener(name,fn){this.listeners[name]=fn;}};
 const calls=[],responses=[];let reloads=0;
 const location={search:'',href:'https://example.test/participants/',reload(){reloads++;}};
 const document={querySelector:()=>root,getElementById:()=>({textContent:'"signed-token"'}),createElement:()=>new Element()};window.document=document;
 const context={window,document,location,URL,URLSearchParams,history:{replaceState(a,b,url){location.href=String(url);}},
 fetch:async(url,options)=>{calls.push(JSON.parse(options.body));const response=responses.shift()||{saved:false,confirmation:'signed-impact',impact:{changes:[],teams:[],ended_leaders:[]}};if(response instanceof Error)throw response;return {ok:!response.error,json:async()=>response};}};
 vm.runInNewContext(source,context);
 function change(index,value){rows[index].select.value=value;rows[index].select.fire('change',{target:{value}});}
 return {fields,rows,buttons,counts,links,calls,responses,window,change,get reloads(){return reloads;}};
}
test('both Save buttons start disabled and enable for the same pending edits',()=>{const f=fixture();assert.ok(f.buttons.every(b=>b.disabled));f.change(0,'20');assert.ok(f.buttons.every(b=>!b.disabled));assert.ok(f.counts.every(c=>c.textContent==='1 unsaved change'));});
test('top Save includes hidden edits after search and Team filtering',async()=>{const f=fixture();f.change(0,'20');f.change(1,'10');f.fields['[data-search]'].value='Gamma';f.fields['[data-search]'].fire('input');assert.equal(f.rows[0].hidden,true);await f.buttons[0].fire('click');assert.deepEqual(f.calls[0].changes,[{enrollment:1,team:20},{enrollment:2,team:10}]);});
test('bottom Save includes edits hidden by Team filter and sorting',async()=>{const f=fixture();f.change(0,'20');f.fields['[data-team-filter]'].value='';f.fields['[data-team-filter]'].fire('change');f.links[1].fire('click',{preventDefault(){}});await f.buttons[1].fire('click');assert.equal(f.calls[0].changes.length,1);assert.equal(f.calls[0].changes[0].enrollment,1);});
test('abandon warning remains until all changes reverted',()=>{const f=fixture();f.change(0,'20');let warned=false;f.window.listeners.beforeunload({preventDefault(){warned=true;}});assert.equal(warned,true);f.change(0,'10');warned=false;f.window.listeners.beforeunload({preventDefault(){warned=true;}});assert.equal(warned,false);assert.ok(f.buttons.every(b=>b.disabled));});
test('confirmation retains all changes and uses exactly one signed impact',async()=>{const f=fixture();f.change(0,'20');await f.buttons[0].fire('click');assert.equal(f.fields['[data-impact]'].hidden,false);f.responses.push({saved:true});await f.fields['[data-confirm]'].fire('click');assert.equal(f.calls[1].confirmation,'signed-impact');assert.deepEqual(f.calls[1].changes,f.calls[0].changes);assert.equal(f.reloads,1);let warned=false;f.window.listeners.beforeunload({preventDefault(){warned=true;}});assert.equal(warned,false);});
test('editing invalidates a prior impact; cancel preserves pending changes',async()=>{const f=fixture();f.change(0,'20');await f.buttons[0].fire('click');f.fields['[data-cancel]'].fire('click');assert.equal(f.fields['[data-impact]'].hidden,true);assert.ok(f.counts[0].textContent.includes('1'));f.change(1,'10');await f.fields['[data-confirm]'].fire('click');assert.equal(f.calls.length,1);});
test('errors retain pending changes and prevent duplicate in-flight submissions',async()=>{const f=fixture();f.change(0,'20');f.responses.push({error:'Roster changed'});const first=f.buttons[0].fire('click');const second=f.buttons[1].fire('click');await Promise.all([first,second]);assert.equal(f.calls.length,1);assert.equal(f.fields['[data-error]'].hidden,false);assert.equal(f.counts[0].textContent,'1 unsaved change');});
test('impact labels are inserted as text, never HTML',async()=>{const f=fixture();f.change(0,'20');f.responses.push({saved:false,confirmation:'proof',impact:{changes:[{reader:'<script>evil</script>',from:'North',to:'South',credit_moves:true,points:5,ends_leadership:true}],teams:[{name:'<b>Team</b>',before:10,after:5}],ended_leaders:[1]}});await f.buttons[0].fire('click');const children=f.fields['[data-impact-content]'].children;assert.equal(children.length,2);assert.ok(children[0].textContent.includes('<script>evil</script>'));assert.equal(children[0].innerHTML,undefined);assert.ok(children[0].textContent.includes('Team Leader appointment will end'));assert.ok(!children[1].textContent.includes('Team Leader'));});

test('appointment removal appears only on the changed affected Reader',async()=>{const f=fixture();f.change(0,'20');f.responses.push({saved:false,confirmation:'proof',impact:{changes:[{reader:'Alpha',from:'North',to:'South',credit_moves:false,points:0,ends_leadership:true},{reader:'Beta',from:'South',to:'North',credit_moves:false,points:0,ends_leadership:false}],teams:[],ended_leaders:[1]}});await f.buttons[0].fire('click');const children=f.fields['[data-impact-content]'].children;assert.equal(children.length,2);assert.ok(children[0].textContent.includes('Team Leader appointment will end'));assert.ok(!children[1].textContent.includes('Team Leader'));});

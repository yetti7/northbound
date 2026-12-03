const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const script=fs.readFileSync('templates/core/game_reward_form.html','utf8').match(/<script>([\s\S]*?)<\/script>/)[1];
for(const [value,readerVisible,teamVisible] of [['reader',true,false],['team',false,true],['team_direct',false,true],['challenge',false,false]]) {
 const select={value,addEventListener(name,fn){this.changed=fn;}};
 const readerSelect={value:'previous-reader'},teamSelect={value:'previous-team'};
 const reader={querySelector(){return readerSelect;}},team={querySelector(){return teamSelect;}};
 const form={querySelector(name){return {'[name=target_type]':select,'[data-target-reader]':reader,'[data-target-team]':team}[name];}};
 vm.runInNewContext(script,{document:{addEventListener(name,fn){fn();},querySelector(){return form;}}});
 assert.equal(reader.hidden,!readerVisible);assert.equal(team.hidden,!teamVisible);
 assert.equal(readerSelect.disabled,!readerVisible);assert.equal(teamSelect.disabled,!teamVisible);
 select.value='team_direct';select.changed();assert.equal(team.hidden,false);assert.equal(readerSelect.disabled,true);
}
console.log('4 focused H2 assignment-selector cases passed.');

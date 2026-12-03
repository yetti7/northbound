/* One state store owns every pending selection, including filtered-out Readers. */
(function (global) {
  'use strict';
  class RosterState {
    constructor(rows) {
      this.rows = new Map(rows.map(row => [String(row.id), {...row, team: String(row.team || '')}]));
      this.pending = new Map();
    }
    team(id) { id = String(id); return this.pending.has(id) ? this.pending.get(id) : this.rows.get(id).team; }
    change(id, team) {
      id = String(id); team = String(team || '');
      if (!this.rows.get(id)?.editable) throw new Error('This Reader cannot be assigned.');
      if (this.rows.get(id).team === team) this.pending.delete(id);
      else this.pending.set(id, team);
    }
    payload() {
      return [...this.pending].sort((a,b) => Number(a[0])-Number(b[0]))
        .map(([id,team]) => ({enrollment: Number(id), team: team ? Number(team) : null}));
    }
    visible(query, team, sort, direction, names) {
      const text = query.trim().toLocaleLowerCase();
      const result = [...this.rows.values()].filter(row =>
        (team === 'all' || this.team(row.id) === team) &&
        (row.reader + ' ' + (row.extra || '')).toLocaleLowerCase().includes(text));
      const compare = (a,b) => a.localeCompare(b, undefined, {sensitivity:'base',numeric:true});
      const name = row => this.team(row.id) === '' ? '' : names[this.team(row.id)] || row.teamName || '';
      result.sort((a,b) => ((sort === 'team' ? compare(name(a),name(b)) : compare(a.reader,b.reader)) ||
        compare(a.reader,b.reader) || Number(a.id)-Number(b.id)) * (direction === 'desc' ? -1 : 1));
      return result;
    }
  }
  if (typeof module !== 'undefined' && module.exports) module.exports = {RosterState};
  if (!global.document) return;
  const root = document.querySelector('[data-participant-management]');
  if (!root) return;
  const find = selector => root.querySelector(selector);
  const rows = [...root.querySelectorAll('[data-row]')];
  const elements = new Map(rows.map(row => [row.dataset.id,row]));
  const state = new RosterState(rows.map(row => ({id:row.dataset.id,reader:row.dataset.reader,
    team:row.dataset.team,teamName:row.dataset.teamName,extra:row.dataset.searchExtra,
    editable:Boolean(row.querySelector('[data-team-select]'))})));
  const names = Object.fromEntries([...find('[data-team-filter]').options].map(option => [option.value,option.value ? option.textContent : '']));
  let sort = root.dataset.sort, direction = root.dataset.direction, busy = false, confirmation = null;
  const error = find('[data-error]'), panel = find('[data-impact]');
  const search = find('[data-search]'), filter = find('[data-team-filter]');
  const params = new URLSearchParams(location.search);
  search.value = params.get('q') || '';
  if ([...filter.options].some(option => option.value === params.get('team'))) filter.value = params.get('team');
  function dismissImpact() { confirmation = null; panel.hidden = true; }
  function render() {
    const visible = state.visible(search.value,filter.value,sort,direction,names);
    rows.forEach(row => { row.hidden = true; });
    visible.forEach(row => { const element = elements.get(String(row.id));element.hidden = false;find('[data-rows]').appendChild(element); });
    rows.forEach(row => {
      row.toggleAttribute('data-dirty',state.pending.has(row.dataset.id));
      const select = row.querySelector('[data-team-select]');
      if (select) { select.value = state.team(row.dataset.id);select.disabled = busy; }
    });
    root.querySelectorAll('[data-pending-count]').forEach(label => {label.textContent = state.pending.size ?
      `${state.pending.size} unsaved ${state.pending.size === 1 ? 'change' : 'changes'}` : 'No unsaved changes';});
    root.querySelectorAll('[data-save]').forEach(button => {button.disabled = busy || !state.pending.size;});
    find('[data-confirm]').disabled = busy;
    find('[data-cancel]').disabled = busy;
    find('[data-visible-count]').textContent = `${visible.length} of ${rows.length} participants`;
    find('[data-empty]').hidden = visible.length !== 0 || !rows.length;
    root.querySelectorAll('[data-sort-indicator]').forEach(indicator => {indicator.textContent =
      indicator.dataset.sortIndicator === sort ? (direction === 'asc' ? '↑' : '↓') : '';});
    root.querySelectorAll('[data-sort-key]').forEach(link => link.closest('th').setAttribute('aria-sort',
      link.dataset.sortKey === sort ? (direction === 'asc' ? 'ascending' : 'descending') : 'none'));
  }
  function rememberView() {
    const url = new URL(location.href);
    url.searchParams.set('sort',sort);url.searchParams.set('direction',direction);
    if (search.value) url.searchParams.set('q',search.value);else url.searchParams.delete('q');
    if (filter.value !== 'all') url.searchParams.set('team',filter.value);else url.searchParams.delete('team');
    history.replaceState(null,'',url);
  }
  rows.forEach(row => row.querySelector('[data-team-select]')?.addEventListener('change',event => {
    state.change(row.dataset.id,event.target.value);dismissImpact();error.hidden = true;render();
  }));
  search.addEventListener('input',() => {render();rememberView();});
  filter.addEventListener('change',() => {render();rememberView();});
  root.querySelectorAll('[data-sort-key]').forEach(link => link.addEventListener('click',event => {
    event.preventDefault();const key = link.dataset.sortKey;
    direction = key === sort && direction === 'asc' ? 'desc' : 'asc';sort = key;render();rememberView();
  }));
  function showImpact(data) {
    confirmation = data.confirmation;
    const content = find('[data-impact-content]');content.replaceChildren();
    const add = text => {const p = document.createElement('p');p.textContent = text;content.appendChild(p);};
    data.impact.changes.forEach(row => add(`${row.reader}: ${row.from} → ${row.to}${row.credit_moves ? ` · ${row.points} points move with this Reader` : ''}${row.ends_leadership ? ' · Team Leader appointment will end' : ''}`));
    data.impact.teams.filter(team => team.before !== team.after).forEach(team => add(`${team.name}: ${team.before} → ${team.after} points`));
    panel.hidden = false;panel.scrollIntoView({block:'nearest'});
  }
  async function save(confirm) {
    if (busy || !state.pending.size || (confirm && !confirmation)) return;
    busy = true;error.hidden = true;render();
    try {
      const response = await fetch(root.dataset.endpoint,{method:'POST',credentials:'same-origin',
        headers:{'Content-Type':'application/json','X-CSRFToken':find('[name=csrfmiddlewaretoken]').value},
        body:JSON.stringify({token:JSON.parse(document.getElementById('participant-roster-token').textContent),
          changes:state.payload(),...(confirm ? {confirmation} : {})})});
      if (response.redirected) throw new Error('Your session changed. Reload before saving.');
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || 'Changes were not saved. Reload and check the roster.');
      if (data.saved) {state.pending.clear();location.reload();return;}
      showImpact(data);
    } catch (exc) {
      dismissImpact();error.textContent = exc.message || 'Could not confirm whether changes saved. Reload to check the roster before retrying.';error.hidden = false;
    } finally {busy = false;render();}
  }
  root.querySelectorAll('[data-save]').forEach(button => button.addEventListener('click',() => save(false)));
  find('[data-confirm]').addEventListener('click',() => save(true));
  find('[data-cancel]').addEventListener('click',() => {dismissImpact();render();});
  global.addEventListener('beforeunload',event => {if (state.pending.size) {event.preventDefault();event.returnValue = '';}});
  find('[data-tools]').hidden = false;
  render();
})(typeof window !== 'undefined' ? window : globalThis);

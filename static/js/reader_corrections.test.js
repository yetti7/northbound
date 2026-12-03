const test = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, 'reader_corrections.js'), 'utf8');
function fixture() {
  const listeners = {}, timers = [], calls = [], replaced = [];
  const status = {textContent: ''}, approve = {disabled: false}, impact = {hidden: false};
  const form = {isConnected: true, action: '/audit/', value: '400', elements: {request_id: {value: '7'}, token: {value: 'old-signed-token'}},
    querySelector(selector) { return selector.includes('refresh-status') ? status : selector.includes('impact') ? impact : approve; },
    closest() { return {replaceWith(card) { replaced.push(card.html); form.isConnected = false; }}; }};
  class Data {
    constructor(current) { this.fields = new Map([['approved_pages', current.value]]); }
    set(key, value) { this.fields.set(key, value); }
    get(key) { return this.fields.get(key); }
  }
  const document = {addEventListener(name, fn) { listeners[name] = fn; }, createElement() {
    const fragment = {content: {firstElementChild: {html: ''}}};
    Object.defineProperty(fragment, 'innerHTML', {set(html) { this.content.firstElementChild.html = html; }}); return fragment;
  }};
  vm.runInNewContext(source, {document, FormData: Data, setTimeout(fn) { timers.push(fn); return timers.length; }, clearTimeout() {},
    fetch(url, options) { return new Promise((resolve, reject) => calls.push({url, options, resolve, reject})); }});
  const input = () => listeners.input({target: {name: 'approved_pages', closest: () => form}});
  return {form, status, approve, impact, input, timers, calls, replaced};
}
const tick = () => new Promise(resolve => setImmediate(resolve));
test('editing proposed pages invalidates the old token and disables stale approval', () => {
  const f = fixture(); f.input();
  assert.equal(f.form.elements.token.value, ''); assert.equal(f.approve.disabled, true); assert.equal(f.impact.hidden, true);
});
test('an older impact response cannot overwrite newer proposed pages', async () => {
  const f = fixture(); f.input(); const first = f.timers[0]();
  f.form.value = '375'; f.input(); const second = f.timers[1]();
  assert.equal(f.calls[1].options.body.get('approved_pages'), '375');
  assert.equal(f.calls[1].options.credentials, 'same-origin');
  f.calls[0].resolve({ok: true, json: async () => ({html: 'old impact'})}); await first; await tick();
  assert.deepEqual(f.replaced, []);
  f.calls[1].resolve({ok: true, json: async () => ({html: 'latest impact'})}); await second; await tick();
  assert.deepEqual(f.replaced, ['latest impact']);
});
test('failed refresh leaves approval disabled and explains recovery', async () => {
  const f = fixture(); f.input(); const running = f.timers[0]();
  f.calls[0].resolve({ok: false}); await running;
  assert.equal(f.approve.disabled, true); assert.equal(f.form.elements.token.value, '');
  assert.match(f.status.textContent, /Reload/); assert.deepEqual(f.replaced, []);
});

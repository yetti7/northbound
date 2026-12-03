(() => {
  const revisions = new Map();
  const timers = new Map();
  async function refresh(form, revision) {
    const id = form.elements.request_id.value;
    const status = form.querySelector('[data-correction-refresh-status]');
    status.textContent = 'Updating impact…';
    try {
      const data = new FormData(form); data.set('correction_action', 'preview');
      const response = await fetch(form.action, {method: 'POST', body: data, credentials: 'same-origin', headers: {'X-Requested-With': 'XMLHttpRequest'}});
      if (!response.ok) throw new Error('Reload to refresh the correction impact.');
      const result = await response.json();
      if (revisions.get(id) !== revision || !form.isConnected) return;
      const fragment = document.createElement('template'); fragment.innerHTML = result.html;
      form.closest('[data-reader-correction]').replaceWith(fragment.content.firstElementChild);
    } catch (error) {
      if (form.isConnected && revisions.get(id) === revision) status.textContent = error.message;
    }
  }
  document.addEventListener('input', event => {
    const form = event.target.closest('[data-correction-request-form]');
    if (!form || !['approved_pages', 'note'].includes(event.target.name)) return;
    const id = form.elements.request_id.value;
    const revision = (revisions.get(id) || 0) + 1; revisions.set(id, revision);
    form.elements.token.value = '';
    const approve = form.querySelector('[value="approve"]'); if (approve) approve.disabled = true;
    const impact = form.querySelector('[data-correction-impact]'); if (impact) impact.hidden = true;
    clearTimeout(timers.get(id));
    timers.set(id, setTimeout(() => refresh(form, revision), 500));
  });
})();

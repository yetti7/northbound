(() => {
  const form = document.querySelector('[data-unified-review]');
  if (!form) return;
  const value = name => {
    const field = form.querySelector(`[name="${name}"]`);
    return field?.type === 'radio' ? form.querySelector(`[name="${name}"]:checked`)?.value : field?.value;
  };
  function update() {
    for (const row of form.querySelectorAll('[data-audit-reason-for]'))
      row.hidden = value(row.dataset.auditReasonFor) !== (row.dataset.auditReasonValue || 'rejected');
  }
  form.addEventListener('change', update); update();
})();

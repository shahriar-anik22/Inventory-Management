document.querySelectorAll('.search').forEach(box => box.addEventListener('input', () => {
  document.querySelectorAll('table tr:not(:first-child)').forEach(row => {
    row.hidden = !row.textContent.toLowerCase().includes(box.value.toLowerCase());
  });
}));
document.querySelectorAll('form[data-confirm]').forEach(form => form.addEventListener('submit', e => {
  if (!confirm(form.dataset.confirm)) e.preventDefault();
}));
document.getElementById('print')?.addEventListener('click', () => print());

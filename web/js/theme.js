(async function () {
  const saved = await window.aldiqqa.settings.get('ui.theme', 'light');
  document.documentElement.setAttribute('data-theme', saved);

  window.applyTheme = async function (theme) {
    document.documentElement.setAttribute('data-theme', theme);
    await window.aldiqqa.settings.set('ui.theme', theme);
  };

  window.toggleTheme = async function () {
    const current = document.documentElement.getAttribute('data-theme') || 'light';
    const next = current === 'light' ? 'dark' : 'light';
    await window.applyTheme(next);
    return next;
  };
})();

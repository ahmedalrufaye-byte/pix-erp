(async function () {
  const { hasSession } = await window.API.initApi();

  if (!hasSession) {
    window.aldiqqa.nav.goTo('login.html');
    return;
  }

  const userLabel = document.getElementById('userLabel');
  const branchSelect = document.getElementById('branchSelect');
  const themeToggle = document.getElementById('themeToggle');
  const logoutBtn = document.getElementById('logoutBtn');
  const homeBtn = document.getElementById('homeBtn');

  try {
    const me = await window.API.apiRequest('/users/me');
    userLabel.textContent = me.full_name || me.username || me.email || '';
  } catch (err) {
    if (err instanceof window.API.ApiError && err.status === 401) {
      window.aldiqqa.nav.goTo('login.html');
      return;
    }
    userLabel.textContent = 'غير متصل بالخادم';
  }

  try {
    const branches = await window.API.apiRequest('/branches');
    (branches.items || branches || []).forEach((b) => {
      const opt = document.createElement('option');
      opt.value = b.id;
      opt.textContent = b.name;
      branchSelect.appendChild(opt);
    });
  } catch (_) {
    // تجاهل بصمت — بعض الأدوار مقيّدة بفرعها ولا تحتاج هذه القائمة
  }

  branchSelect.addEventListener('change', () => {
    window.Router.setBranchFilter(branchSelect.value);
    window.Router.navigateTo(window.Router.getCurrentPage());
  });

  themeToggle.addEventListener('click', async () => {
    await window.toggleTheme();
  });

  logoutBtn.addEventListener('click', async () => {
    await window.API.logout();
    window.aldiqqa.nav.goTo('login.html');
  });

  homeBtn.addEventListener('click', () => {
    window.Router.navigateTo('overview');
  });

  window.Router.navigateTo('overview');
})();

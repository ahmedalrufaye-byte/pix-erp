(async function () {
  const { hasSession } = await window.API.initApi();

  const form = document.getElementById('loginForm');
  const submitBtn = document.getElementById('submitBtn');
  const errorBanner = document.getElementById('errorBanner');
  const toggleServer = document.getElementById('toggleServer');
  const serverRow = document.getElementById('serverRow');
  const serverInput = document.getElementById('serverInput');
  const saveServerBtn = document.getElementById('saveServerBtn');

  serverInput.value = window.API.getApiBase();

  // نتذكّر آخر معرّف دخول (بريد/هاتف) استخدمه المستخدم بنجاح - بدون كلمة المرور أبدًا لأسباب أمنية
  const identifierInput = document.getElementById('identifier');
  const lastIdentifier = await window.aldiqqa.settings.get('auth.lastIdentifier', '');
  if (lastIdentifier) {
    identifierInput.value = lastIdentifier;
  }

  toggleServer.addEventListener('click', () => {
    serverRow.classList.toggle('show');
  });

  saveServerBtn.addEventListener('click', async () => {
    const url = serverInput.value.trim().replace(/\/$/, '');
    if (url) {
      await window.API.setApiBase(url);
      serverRow.classList.remove('show');
    }
  });

  // إذا كانت هناك جلسة محفوظة، حاول التحقق منها بصمت قبل عرض شاشة الدخول فعليًا
  if (hasSession) {
    try {
      await window.API.apiRequest('/users/me');
      window.aldiqqa.nav.goTo('dashboard.html');
      return;
    } catch (_) {
      // فشل التحقق: أكمل عرض شاشة تسجيل الدخول العادية
    }
  }

  function showError(message) {
    errorBanner.textContent = message;
    errorBanner.classList.add('show');
  }

  function clearError() {
    errorBanner.classList.remove('show');
  }

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    clearError();

    const identifier = document.getElementById('identifier').value.trim();
    const password = document.getElementById('password').value;

    if (!identifier || !password) {
      showError('الرجاء تعبئة جميع الحقول');
      return;
    }

    submitBtn.disabled = true;
    submitBtn.textContent = 'جارٍ تسجيل الدخول...';

    try {
      await window.API.login(identifier, password);
      await window.aldiqqa.settings.set('auth.lastIdentifier', identifier);
      window.aldiqqa.nav.goTo('dashboard.html');
    } catch (err) {
      showError(err.message || 'تعذّر تسجيل الدخول، تحقق من الاتصال بالخادم');
      submitBtn.disabled = false;
      submitBtn.textContent = 'تسجيل الدخول';
    }
  });
})();

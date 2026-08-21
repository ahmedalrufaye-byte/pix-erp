// طبقة اتصال موحّدة بالـ Backend (FastAPI) — نفس المنطق المستخدم في تطبيق الموبايل
// عدّل المسارات تحت "المسارات" إذا كانت تختلف عن الـ Backend الفعلي لديك.

const DEFAULT_API_BASE = 'http://34.18.119.65:8001/api/v1';

const ENDPOINTS = {
  login: '/auth/login',
  refresh: '/auth/refresh',
  me: '/users/me',
};

let accessToken = null;
let refreshToken = null;
let apiBase = DEFAULT_API_BASE;
let refreshingPromise = null;

async function initApi() {
  apiBase = await window.aldiqqa.settings.get('api.base', DEFAULT_API_BASE);
  const saved = await window.aldiqqa.auth.loadTokens();
  if (saved) {
    accessToken = saved.access_token;
    refreshToken = saved.refresh_token;
  }
  return { hasSession: !!accessToken };
}

async function setApiBase(url) {
  apiBase = url;
  await window.aldiqqa.settings.set('api.base', url);
}

function getApiBase() {
  return apiBase;
}

async function persistTokens() {
  await window.aldiqqa.auth.saveTokens({ access_token: accessToken, refresh_token: refreshToken });
}

async function login(identifier, password) {
  let res;
  try {
    res = await fetch(apiBase + ENDPOINTS.login, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ identifier, password }),
    });
  } catch (networkErr) {
    throw new Error(`تعذّر الاتصال بالخادم (${apiBase}) — تأكد أن الباك إند يعمل ورابط الاتصال صحيح`);
  }

  if (!res.ok) {
    let message = 'فشل تسجيل الدخول';
    try {
      const data = await res.json();
      message = data.detail || message;
    } catch (_) {}
    throw new Error(message);
  }

  const data = await res.json();
  accessToken = data.access_token;
  refreshToken = data.refresh_token;
  await persistTokens();
  return data;
}

async function logout() {
  accessToken = null;
  refreshToken = null;
  await window.aldiqqa.auth.clearTokens();
}

async function tryRefresh() {
  if (!refreshToken) return false;
  if (refreshingPromise) return refreshingPromise;

  refreshingPromise = (async () => {
    try {
      const res = await fetch(apiBase + ENDPOINTS.refresh, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh_token: refreshToken }),
      });
      if (!res.ok) {
        await logout();
        return false;
      }
      const data = await res.json();
      accessToken = data.access_token;
      if (data.refresh_token) refreshToken = data.refresh_token;
      await persistTokens();
      return true;
    } catch (_) {
      return false;
    } finally {
      refreshingPromise = null;
    }
  })();

  return refreshingPromise;
}

// طلب عام مع حقن التوكن وإعادة المحاولة مرة واحدة بعد تجديد التوكن عند 401
async function apiRequest(path, { method = 'GET', body, params, retry = true } = {}) {
  let url = apiBase + path;
  if (params) {
    const qs = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== undefined && v !== null)
    ).toString();
    if (qs) url += (url.includes('?') ? '&' : '?') + qs;
  }

  const headers = { 'Content-Type': 'application/json' };
  if (accessToken) headers['Authorization'] = 'Bearer ' + accessToken;

  let res;
  try {
    res = await fetch(url, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch (networkErr) {
    // فشل الاتصال نفسه (سيرفر غير مشغّل، رابط خاطئ، لا يوجد إنترنت...) - وليس خطأ من السيرفر
    throw new ApiError(`تعذّر الاتصال بالخادم (${apiBase}) — تأكد أن الباك إند يعمل ورابط الاتصال صحيح`, 0);
  }

  if (res.status === 401 && retry) {
    const refreshed = await tryRefresh();
    if (refreshed) {
      return apiRequest(path, { method, body, params, retry: false });
    }
    throw new ApiError('انتهت صلاحية الجلسة، الرجاء تسجيل الدخول من جديد', 401);
  }

  if (!res.ok) {
    let message = `حدث خطأ غير متوقع (${res.status})`;
    try {
      const data = await res.json();
      message = data.detail || message;
    } catch (_) {}
    throw new ApiError(message, res.status);
  }

  if (res.status === 204) return null;
  return res.json();
}

class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

function isAuthenticated() {
  return !!accessToken;
}

// طلب يرجّع ملف ثنائي (PDF مثلاً) بدل JSON - يحتاج ترويسة Authorization فما يصير رابط <a> عادي مباشرة
async function apiRequestBlob(path) {
  let res;
  try {
    res = await fetch(apiBase + path, {
      headers: accessToken ? { Authorization: 'Bearer ' + accessToken } : {},
    });
  } catch (networkErr) {
    throw new ApiError(`تعذّر الاتصال بالخادم (${apiBase}) — تأكد أن الباك إند يعمل ورابط الاتصال صحيح`, 0);
  }
  if (!res.ok) {
    throw new ApiError(`حدث خطأ غير متوقع (${res.status})`, res.status);
  }
  return res.blob();
}

window.API = {
  initApi,
  login,
  logout,
  apiRequest,
  apiRequestBlob,
  isAuthenticated,
  setApiBase,
  getApiBase,
  ApiError,
};

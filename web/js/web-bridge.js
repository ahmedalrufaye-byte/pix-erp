window.aldiqqa = {
  auth: {
    async saveTokens(tokens) {
      sessionStorage.setItem('pix.access_token', tokens?.access_token || '');
      sessionStorage.setItem('pix.refresh_token', tokens?.refresh_token || '');
      return true;
    },

    async loadTokens() {
      const access_token = sessionStorage.getItem('pix.access_token');
      const refresh_token = sessionStorage.getItem('pix.refresh_token');

      if (!access_token && !refresh_token) return null;

      return { access_token, refresh_token };
    },

    async clearTokens() {
      sessionStorage.removeItem('pix.access_token');
      sessionStorage.removeItem('pix.refresh_token');
      return true;
    }
  },

  settings: {
    async get(key, defaultValue) {
      const value = localStorage.getItem(`pix.${key}`);
      return value === null ? defaultValue : value;
    },

    async set(key, value) {
      localStorage.setItem(`pix.${key}`, String(value));
      return true;
    }
  },

  nav: {
    async goTo(page) {
      window.location.href = page;
      return true;
    }
  },

  shell: {
    async openExternal(url) {
      window.open(url, '_blank', 'noopener,noreferrer');
      return true;
    }
  }
};
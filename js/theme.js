(() => {
  const root = document.documentElement;
  const key = 'vvz-theme';
  const labels = {
    fr: ['Thème clair', 'Activer le thème clair', 'Activer le thème sombre'],
    en: ['Light theme', 'Switch to light theme', 'Switch to dark theme'],
    ru: ['Светлая тема', 'Включить светлую тему', 'Включить тёмную тему'],
  };
  const [label, showLight, showDark] = labels[root.lang.split('-')[0]] || labels.en;
  let button;

  function readTheme() {
    try {
      return localStorage.getItem(key) === 'light' ? 'light' : 'dark';
    } catch {
      return 'dark';
    }
  }

  function apply(theme) {
    root.dataset.theme = theme;
    if (button) {
      button.setAttribute('aria-pressed', String(theme === 'light'));
      button.title = theme === 'light' ? showDark : showLight;
    }
  }

  // This script runs in the head, before the document can paint.
  apply(readTheme());

  function mount(host) {
    button = document.createElement('button');
    button.type = 'button';
    button.className = 'vvz-theme-toggle';
    button.setAttribute('aria-label', label);
    button.innerHTML = `
      <svg class="vvz-theme-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true">
        <circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42m0-14.14-1.42 1.42m-11.3 11.3-1.42 1.42"/>
      </svg>
      <svg class="vvz-theme-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" aria-hidden="true">
        <path d="M20.9 13A9 9 0 0 1 11 3.1a9 9 0 1 0 9.9 9.9Z"/>
      </svg>`;
    button.addEventListener('click', () => {
      const theme = root.dataset.theme === 'light' ? 'dark' : 'light';
      apply(theme);
      try {
        localStorage.setItem(key, theme);
      } catch {
        // The current page can still switch when storage is disabled.
      }
    });
    apply(root.dataset.theme);
    host.append(button);
  }

  document.addEventListener('DOMContentLoaded', () => {
    const presentation = document.getElementById('root');
    if (presentation && root.hasAttribute('data-vvz-presentation')) {
      const observer = new MutationObserver(mountPresentation);
      function mountPresentation() {
        const host = presentation.querySelector('[data-vvz-theme-host]');
        if (host) {
          observer.disconnect();
          mount(host);
        }
      }
      observer.observe(presentation, { childList: true, subtree: true });
      mountPresentation();
      return;
    }
    const header = document.querySelector('.header-row--brand .navRight, header .top-inner, header .nav') || document.querySelector('.header-row--brand') || document.querySelector('header');
    // Thank-you pages have no header.
    const host = header || document.querySelector('main');
    if (!host) return;
    mount(host);
    if (!header) {
      button.classList.add('vvz-theme-toggle--standalone');
      host.prepend(button);
    }
  }, { once: true });

  window.addEventListener('storage', (event) => {
    if (event.key === key || event.key === null) apply(readTheme());
  });
  window.addEventListener('pageshow', (event) => {
    if (event.persisted) apply(readTheme());
  });
})();

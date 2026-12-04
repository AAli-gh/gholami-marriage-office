(() => {
  const inject = async (selector, path) => {
    const mount = document.querySelector(selector);
    if (!mount) return;
    try {
      const componentUrl = new URL(path, document.baseURI);
      componentUrl.searchParams.set('v', '20261206');
      const response = await fetch(componentUrl);
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      mount.innerHTML = await response.text();
    } catch (error) {
      console.error(`Could not load ${path}`, error);
      mount.innerHTML = '<p class="component-error">بخشی از صفحه بارگیری نشد. صفحه را دوباره بارگذاری کنید.</p>';
    }
  };

  Promise.all([
    inject('[data-site-header]', 'components/header.html'),
    inject('[data-site-footer]', 'components/footer.html'),
  ]).then(() => {
    const currentPage = location.pathname.split('/').pop() || 'index.html';
    document.querySelectorAll('.main-nav [data-page]').forEach(link => {
      if (link.dataset.page === currentPage) {
        link.classList.add('active');
        link.setAttribute('aria-current', 'page');
      }
    });

    const toggle = document.querySelector('.menu-toggle');
    const nav = document.querySelector('.main-nav');
    if (!toggle || !nav) return;
    const closeMenu = ({ restoreFocus = false } = {}) => {
      nav.classList.remove('open');
      toggle.setAttribute('aria-expanded', 'false');
      toggle.setAttribute('aria-label', 'باز کردن منو');
      if (restoreFocus) toggle.focus();
    };

    toggle.addEventListener('click', () => {
      const open = nav.classList.toggle('open');
      toggle.setAttribute('aria-expanded', String(open));
      toggle.setAttribute('aria-label', open ? 'بستن منو' : 'باز کردن منو');
    });
    nav.querySelectorAll('a').forEach(link => link.addEventListener('click', () => closeMenu()));
    document.addEventListener('keydown', event => {
      if (event.key === 'Escape' && nav.classList.contains('open')) closeMenu({ restoreFocus: true });
    });
    document.addEventListener('pointerdown', event => {
      if (nav.classList.contains('open') && !nav.contains(event.target) && !toggle.contains(event.target)) closeMenu();
    });
  });

  if ('IntersectionObserver' in window && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    document.documentElement.classList.add('js-motion');
    const observer = new IntersectionObserver(entries => entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add('visible');
        observer.unobserve(entry.target);
      }
    }), { threshold: 0.08 });
    document.querySelectorAll('.reveal').forEach(element => observer.observe(element));
  } else {
    document.querySelectorAll('.reveal').forEach(element => element.classList.add('visible'));
  }
})();

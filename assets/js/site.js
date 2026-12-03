(() => {
  const inject = async (selector, path) => {
    const mount = document.querySelector(selector);
    if (!mount) return;
    try {
      const response = await fetch(path);
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      mount.innerHTML = await response.text();
    } catch (error) {
      console.error(`Could not load ${path}`, error);
      mount.innerHTML = `<p class="component-error">بخشی از صفحه بارگیری نشد. صفحه را دوباره بارگذاری کنید.</p>`;
    }
  };

  Promise.all([inject('[data-site-header]', 'components/header.html'), inject('[data-site-footer]', 'components/footer.html')]).then(() => {
    const current = location.pathname.split('/').pop() || 'index.html';
    document.querySelectorAll('.main-nav [data-page]').forEach(link => {
      if (link.dataset.page === current) { link.classList.add('active'); link.setAttribute('aria-current', 'page'); }
    });
    const toggle = document.querySelector('.menu-toggle');
    const nav = document.querySelector('.main-nav');
    toggle?.addEventListener('click', () => {
      const open = nav.classList.toggle('open');
      toggle.setAttribute('aria-expanded', String(open));
      toggle.setAttribute('aria-label', open ? 'بستن منو' : 'باز کردن منو');
    });
    nav?.querySelectorAll('a').forEach(link => link.addEventListener('click', () => {
      nav.classList.remove('open'); toggle?.setAttribute('aria-expanded', 'false');
    }));
  });

  if ('IntersectionObserver' in window && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    const observer = new IntersectionObserver(entries => entries.forEach(entry => {
      if (entry.isIntersecting) { entry.target.classList.add('visible'); observer.unobserve(entry.target); }
    }), { threshold: 0.08 });
    document.querySelectorAll('.reveal').forEach(element => observer.observe(element));
  } else document.querySelectorAll('.reveal').forEach(element => element.classList.add('visible'));
})();

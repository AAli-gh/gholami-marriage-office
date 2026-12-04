(() => {
  const openButton = document.querySelector('#open-site-search');
  const closeButton = document.querySelector('#close-site-search');
  const dialog = document.querySelector('#site-search');
  const input = document.querySelector('#site-search-input');
  const results = document.querySelector('#site-search-results');
  if (!openButton || !closeButton || !dialog || !input || !results) return;

  const pages = [
    ['صفحه اصلی', 'آغاز سایت', 'index.html'],
    ['خدمات', 'ثبت رسمی ازدواج، راهنمای مراجعه', 'services.html'],
    ['مدارک موردنیاز', 'چک‌لیست، مدارک', 'documents.html'],
    ['درباره ما', 'معرفی دفتر', 'about.html'],
    ['تماس با ما', 'نشانی، تلفن، ساعات کاری', 'contact.html'],
    ['سوالات متداول', 'پرسش، پاسخ', 'faq.html'],
    ['پیگیری نوبت', 'کد پیگیری، وضعیت درخواست', 'tracking.html'],
  ];
  const normalize = value => String(value).trim().toLocaleLowerCase('fa');
  let returnFocus = openButton;

  function renderResults() {
    const query = normalize(input.value);
    const matches = pages.filter(([title, keywords]) => normalize(`${title} ${keywords}`).includes(query));
    results.replaceChildren();
    if (!matches.length) {
      const empty = document.createElement('span');
      empty.className = 'search-empty';
      empty.textContent = 'صفحه‌ای با این عبارت پیدا نشد.';
      results.append(empty);
      return;
    }
    matches.forEach(([title, keywords, href]) => {
      const link = document.createElement('a');
      link.href = href;
      link.textContent = title;
      link.setAttribute('aria-label', `${title}؛ ${keywords}`);
      results.append(link);
    });
  }

  function closeDialog() {
    dialog.setAttribute('aria-hidden', 'true');
    returnFocus.focus();
  }

  openButton.addEventListener('click', () => {
    returnFocus = openButton;
    renderResults();
    dialog.setAttribute('aria-hidden', 'false');
    input.focus();
  });
  closeButton.addEventListener('click', closeDialog);
  input.addEventListener('input', renderResults);
  dialog.addEventListener('click', event => {
    if (event.target === dialog) closeDialog();
  });
  document.addEventListener('keydown', event => {
    if (dialog.getAttribute('aria-hidden') !== 'false') return;
    if (event.key === 'Escape') {
      closeDialog();
      return;
    }
    if (event.key !== 'Tab') return;
    const focusable = [...dialog.querySelectorAll('button:not([disabled]), input:not([disabled]), a[href]')];
    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  });
})();

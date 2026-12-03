(() => {
  const digits = value => String(value).replace(/[۰-۹٠-٩]/g, digit => {
    const persian = '۰۱۲۳۴۵۶۷۸۹'.indexOf(digit);
    return String(persian >= 0 ? persian : '٠١٢٣٤٥٦٧٨٩'.indexOf(digit));
  });

  const printButton = document.querySelector('#print-documents');
  printButton?.addEventListener('click', () => window.print());

  let docFilters = [...document.querySelectorAll('[data-doc-filter]')];
  let docItems = [...document.querySelectorAll('.check-item')];
  const bindDocFilters = () => {
    docFilters = [...document.querySelectorAll('[data-doc-filter]')];
    docFilters.forEach(button => button.addEventListener('click', () => {
      docFilters.forEach(item => item.classList.toggle('active', item === button));
      docItems.forEach(item => item.classList.toggle('filtered-out', button.dataset.docFilter !== 'all' && item.dataset.category !== button.dataset.docFilter));
    }));
  };
  bindDocFilters();
  const progress = document.querySelector('#check-progress');
  const updateProgress = () => {
    if (!progress) return;
    const checked = docItems.filter(item => item.querySelector('input').checked).length;
    const fa = value => new Intl.NumberFormat('fa-IR').format(value);
    progress.textContent = `${fa(checked)} از ${fa(docItems.length)} مورد`;
  };
  const bindDocumentChecks = () => {
    docItems = [...document.querySelectorAll('.check-item')];
    docItems.forEach(item => item.querySelector('input')?.addEventListener('change', updateProgress));
    updateProgress();
  };
  bindDocumentChecks();
  document.addEventListener('gholami:documents-updated', () => { bindDocumentChecks(); bindDocFilters(); });

  const faqSearch = document.querySelector('#faq-search');
  let faqFilters = [...document.querySelectorAll('[data-faq-filter]')];
  let faqItems = [...document.querySelectorAll('#faq-list details')];
  let activeFaqCategory = 'all';
  const filterFaq = () => {
    if (!faqSearch) return;
    faqItems = [...document.querySelectorAll('#faq-list details')];
    const query = faqSearch.value.trim().toLocaleLowerCase('fa');
    let visible = 0;
    faqItems.forEach(item => {
      const text = `${item.innerText} ${item.dataset.search || ''}`.toLocaleLowerCase('fa');
      const matchesCategory = activeFaqCategory === 'all' || item.dataset.category === activeFaqCategory;
      const matchesQuery = !query || text.includes(query);
      const show = matchesCategory && matchesQuery;
      item.classList.toggle('filtered-out', !show);
      if (!show) item.open = false;
      if (show) visible += 1;
    });
    document.querySelector('#faq-empty')?.toggleAttribute('hidden', visible > 0);
  };
  faqSearch?.addEventListener('input', filterFaq);
  const bindFaqFilters = () => {
    faqFilters = [...document.querySelectorAll('[data-faq-filter]')];
    faqFilters.forEach(button => button.addEventListener('click', () => {
      activeFaqCategory = button.dataset.faqFilter;
      faqFilters.forEach(item => item.classList.toggle('active', item === button));
      filterFaq();
    }));
  };
  bindFaqFilters();
  document.addEventListener('gholami:faqs-updated', () => { activeFaqCategory = 'all'; bindFaqFilters(); filterFaq(); });
  document.addEventListener('keydown', event => {
    if (event.key === '/' && faqSearch && document.activeElement !== faqSearch && !['INPUT', 'TEXTAREA'].includes(document.activeElement.tagName)) {
      event.preventDefault(); faqSearch.focus();
    }
  });

  const contactForm = document.querySelector('#contact-form');
  contactForm?.addEventListener('submit', event => {
    event.preventDefault();
    const data = new FormData(contactForm);
    const name = String(data.get('name') || '').trim();
    const phone = digits(data.get('phone')).replace(/[\s-]/g, '');
    const message = String(data.get('message') || '').trim();
    const result = document.querySelector('#contact-result');
    const setResult = (text, error = false) => {
      result.hidden = false;
      result.textContent = text;
      result.style.background = error ? '#fff1f0' : '#eff8f0';
      result.style.color = error ? '#9b3434' : '#28613b';
    };
    if (name.length < 3) return setResult('لطفاً نام خود را کامل وارد کنید.', true);
    if (!/^09\d{9}$/.test(phone)) return setResult('شماره موبایل را با قالب ۰۹۱۲۳۴۵۶۷۸۹ وارد کنید.', true);
    if (!data.get('topic') || message.length < 8) return setResult('موضوع را انتخاب و پیام خود را کامل‌تر بنویسید.', true);
    setResult('اطلاعات فرم بررسی شد. ارسال پیام در نسخهٔ نمایشی فعال نیست؛ برای پیگیری از اطلاعات تماس دفترخانه استفاده کنید.');
    result.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  });

  const trackingForm = document.querySelector('#tracking-form');
  trackingForm?.addEventListener('submit', event => {
    event.preventDefault();
    const data = new FormData(trackingForm);
    const code = String(data.get('code') || '').trim().toUpperCase();
    const phone = digits(data.get('phone')).replace(/[\s-]/g, '');
    const result = document.querySelector('#tracking-result');
    result.hidden = false; result.replaceChildren();
    if (!/^GH-[A-Z0-9]{4,20}$/.test(code) || !/^09\d{9}$/.test(phone)) {
      result.textContent = 'کد پیگیری یا شماره موبایل را با قالب درست وارد کنید.';
      result.style.background = '#fff1f0'; result.style.color = '#9b3434'; return;
    }
    if (window.GholamiAPI?.configured) {
      window.GholamiAPI.request('appointments/track/', { method: 'POST', body: { tracking_code: code, phone_number: phone } })
        .then(data => renderTrackingResult(data, code, phone, false))
        .catch(error => {
          result.textContent = error.status === 404 ? 'درخواستی با این کد پیگیری و شماره موبایل پیدا نشد.' : (error.message || 'پیگیری انجام نشد. دوباره تلاش کنید.');
          result.style.background = '#f7f3f9'; result.style.color = '#63556c';
        });
      return;
    }
    let appointments = [];
    try { const stored = JSON.parse(localStorage.getItem('gholami-demo-appointments') || '[]'); appointments = Array.isArray(stored) ? stored : []; } catch (_) { appointments = []; }
    const match = appointments.find(item => String(item.trackingCode || '').toUpperCase() === code && digits(item.phone).replace(/[\s-]/g, '') === phone);
    if (!match) {
      result.textContent = 'درخواستی با این کد پیگیری و شماره موبایل در همین مرورگر پیدا نشد. در نسخهٔ نمایشی امکان مشاهدهٔ درخواست‌های دیگر وجود ندارد.';
      result.style.background = '#f7f3f9'; result.style.color = '#63556c'; return;
    }
    const status = { 'در انتظار بررسی': 'pending', 'تأییدشده': 'approved', 'ردشده': 'rejected', 'لغوشده': 'cancelled', 'تکمیل‌شده': 'completed' }[match.status] || 'pending';
    renderTrackingResult({ tracking_code: match.trackingCode, status, status_label: match.status, requested_date: match.date, requested_time: match.time }, code, phone, true);
  });

  function renderTrackingResult(data, code, phone, demo) {
    const result = document.querySelector('#tracking-result');
    result.hidden = false; result.replaceChildren(); result.style.background = ''; result.style.color = '';
    const status = data.status || 'pending';
    const statusClass = { pending: 'pending', approved: 'approved', rejected: 'rejected', cancelled: 'cancelled', completed: 'completed' }[status] || 'pending';
    const heading = document.createElement('div'); heading.className = 'tracking-result-title';
    const title = document.createElement('h3'); title.textContent = 'وضعیت درخواست شما';
    const chip = document.createElement('span'); chip.className = `status-chip ${statusClass}`; chip.textContent = data.status_label || ({ pending: 'در انتظار بررسی', approved: 'تأییدشده', rejected: 'ردشده', cancelled: 'لغوشده', completed: 'تکمیل‌شده' }[status]);
    heading.append(title, chip);
    const note = document.createElement('p'); note.textContent = demo ? 'این درخواست فقط در همین مرورگر ذخیره شده است.' : 'برای هماهنگی نهایی با دفترخانه در تماس باشید.';
    result.append(heading, note);
    const date = data.confirmed_date || data.requested_date;
    const time = data.confirmed_time || data.requested_time;
    if (date && time) { const slot = document.createElement('p'); slot.textContent = `زمان ${data.confirmed_date ? 'قطعی' : 'پیشنهادی'}: ${date} · ${time}`; result.append(slot); }
    if ((status === 'pending' || status === 'approved') && !demo) {
      const cancel = document.createElement('button'); cancel.type = 'button'; cancel.className = 'outline-button cancel-request'; cancel.textContent = 'لغو درخواست';
      cancel.addEventListener('click', async () => {
        if (!window.confirm('درخواست نوبت لغو شود؟')) return;
        cancel.disabled = true;
        try { const updated = await window.GholamiAPI.request('appointments/cancel/', { method: 'POST', body: { tracking_code: code, phone_number: phone } }); renderTrackingResult(updated, code, phone, false); }
        catch (error) { cancel.disabled = false; const message = document.createElement('p'); message.textContent = error.message || 'لغو درخواست انجام نشد.'; result.append(message); }
      });
      result.append(cancel);
    }
    result.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }
})();

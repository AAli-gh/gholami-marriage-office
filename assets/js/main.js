(() => {
  const dateInput = document.querySelector('[name="date"]');
  const form = document.querySelector('#appointment-form');
  const result = document.querySelector('#form-result');
  if (!form || !dateInput || !result) return;

  const timeSelect = form.querySelector('[name="time"]');
  const toEnglishDigits = value => String(value).replace(/[۰-۹٠-٩]/g, digit => {
    const index = '۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩'.indexOf(digit);
    return String(index < 10 ? index : index - 10);
  });
  const today = new Date();
  dateInput.min = new Date(today.getTime() - today.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
  let slotRequestController = null;
  const apiConfigured = Boolean(window.GholamiAPI?.configured);

  function setTimePrompt(message) {
    timeSelect.replaceChildren(new Option(message, ''));
    timeSelect.value = '';
  }
  if (apiConfigured) setTimePrompt('برای دریافت زمان، تاریخ را انتخاب کنید');

  dateInput.addEventListener('change', async () => {
    slotRequestController?.abort();
    if (!apiConfigured) return;
    if (!dateInput.value) {
      timeSelect.disabled = false;
      setTimePrompt('برای دریافت زمان، تاریخ را انتخاب کنید');
      return;
    }

    const requestedDate = dateInput.value;
    const controller = new AbortController();
    slotRequestController = controller;
    timeSelect.disabled = true;
    setTimePrompt('در حال دریافت زمان‌های آزاد…');
    try {
      const data = await window.GholamiAPI.request(
        `appointments/available-slots/?date=${encodeURIComponent(requestedDate)}`,
        { signal: controller.signal },
      );
      if (controller.signal.aborted || dateInput.value !== requestedDate) return;
      const slots = Array.isArray(data.slots) ? data.slots : [];
      setTimePrompt(slots.length ? 'انتخاب ساعت' : 'برای این روز زمانی نیست');
      slots.forEach(slot => timeSelect.add(new Option(slot.label || slot.time, slot.time)));
    } catch (error) {
      if (controller.signal.aborted) return;
      setTimePrompt('دریافت زمان‌ها ناموفق بود؛ تاریخ را دوباره انتخاب کنید');
    } finally {
      if (!controller.signal.aborted) timeSelect.disabled = false;
    }
  });

  form.addEventListener('submit', event => {
    event.preventDefault();
    const data = new FormData(form);
    const name = String(data.get('name') || '').trim();
    const phone = toEnglishDigits(data.get('phone') || '').replace(/[\s()-]/g, '');
    const date = String(data.get('date') || '');
    const requestedTime = String(data.get('time') || '');
    if (name.length < 3) return showError('لطفاً نام و نام خانوادگی را وارد کنید.');
    if (!/^09\d{9}$/.test(phone)) return showError('شماره موبایل معتبر وارد کنید؛ مانند ۰۹۱۲۳۴۵۶۷۸۹.');
    if (!date || date < dateInput.min || !requestedTime) return showError('تاریخ و ساعت پیشنهادی معتبر را انتخاب کنید.');

    const button = form.querySelector('button[type="submit"]');
    button.disabled = true;
    button.setAttribute('aria-busy', 'true');
    if (apiConfigured) {
      window.GholamiAPI.request('appointments/', { method: 'POST', body: {
        full_name: name,
        phone_number: phone,
        requested_date: date,
        requested_time: requestedTime,
        description: data.get('note') || '',
      } }).then(response => {
        showSuccess(response.tracking_code, response.status_label || 'در انتظار بررسی', false);
        button.textContent = 'درخواست ثبت شد ✓';
      }).catch(error => {
        button.disabled = false;
        button.removeAttribute('aria-busy');
        showError(error.message || 'ثبت درخواست انجام نشد. دوباره تلاش کنید.');
      });
      return;
    }

    const trackingCode = createDemoTrackingCode();
    const record = {
      name, phone, date, time: requestedTime,
      note: String(data.get('note') || ''),
      trackingCode,
      status: 'در انتظار بررسی',
    };
    try {
      const stored = JSON.parse(localStorage.getItem('gholami-demo-appointments') || '[]');
      const requests = Array.isArray(stored) ? stored : [];
      requests.push(record);
      localStorage.setItem('gholami-demo-appointments', JSON.stringify(requests));
    } catch (_) { /* Keep the demo response available if browser storage is disabled. */ }
    showSuccess(trackingCode, 'در انتظار بررسی', true);
    button.textContent = 'درخواست ثبت شد ✓';

    function showSuccess(code, statusLabel, demo) {
      result.hidden = false;
      result.style.background = '';
      result.style.color = '';
      result.replaceChildren();
      const summary = document.createElement('p');
      summary.textContent = demo ? 'درخواست در نسخهٔ نمایشی ثبت شد.' : 'درخواست شما ثبت شد؛ نتیجه پس از بررسی دفترخانه اعلام می‌شود.';
      const status = document.createElement('p');
      status.textContent = `وضعیت: ${statusLabel}`;
      const codeLine = document.createElement('p');
      codeLine.append(document.createTextNode('کد پیگیری: '));
      const codeValue = document.createElement('strong');
      codeValue.dir = 'ltr';
      codeValue.textContent = code;
      codeLine.append(codeValue);
      const note = document.createElement('small');
      note.textContent = demo
        ? 'این درخواست فقط در همین مرورگر ذخیره شده و به دفترخانه ارسال نشده است.'
        : 'برای پیگیری، کد و شماره موبایل را نگه دارید. درخواست در انتظار بررسی رزرو قطعی نیست.';
      result.append(summary, status, codeLine, note);
      result.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  });

  function createDemoTrackingCode() {
    let number = '';
    try {
      const random = new Uint32Array(1);
      crypto.getRandomValues(random);
      number = String(random[0] % 1_000_000).padStart(6, '0');
    } catch (_) {
      number = String(Math.floor(Math.random() * 1_000_000)).padStart(6, '0');
    }
    return `GH-${number}`;
  }

  function showError(message) {
    result.hidden = false;
    result.style.background = '#FFF1F0';
    result.style.color = '#9B3434';
    result.textContent = message;
  }
})();

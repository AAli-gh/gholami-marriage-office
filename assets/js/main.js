(() => {
  const dateInput = document.querySelector('[name="date"]');
  const form = document.querySelector('#appointment-form');
  const result = document.querySelector('#form-result');
  if (!form || !dateInput || !result) return;
  const today = new Date();
  dateInput.min = new Date(today.getTime() - today.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
  const timeSelect = form.querySelector('[name="time"]');
  const fallbackTimes = [...timeSelect.options].slice(1).map(option => ({ value: option.value, label: option.textContent }));
  const toEnglishDigits = value => value.replace(/[۰-۹٠-٩]/g, digit => '۰۱۲۳۴۵۶۷۸۹'.indexOf(digit) >= 0 ? '۰۱۲۳۴۵۶۷۸۹'.indexOf(digit) : '٠١٢٣٤٥٦٧٨٩'.indexOf(digit));

  dateInput.addEventListener('change', async () => {
    if (!window.GholamiAPI?.configured || !dateInput.value) return;
    timeSelect.disabled = true;
    timeSelect.replaceChildren(new Option('در حال دریافت زمان‌های آزاد…', ''));
    try {
      const data = await window.GholamiAPI.request(`appointments/available-slots/?date=${encodeURIComponent(dateInput.value)}`);
      const options = (data.slots || []).map(slot => ({ value: slot.time, label: slot.label }));
      timeSelect.replaceChildren(new Option(options.length ? 'انتخاب ساعت' : 'برای این روز زمانی نیست', ''));
      options.forEach(option => timeSelect.add(new Option(option.label, option.value)));
    } catch (_) {
      timeSelect.replaceChildren(new Option('دریافت زمان‌ها ناموفق بود', ''));
    } finally { timeSelect.disabled = false; }
  });

  form.addEventListener('submit', event => {
    event.preventDefault();
    const data = new FormData(form);
    const phone = toEnglishDigits(String(data.get('phone') || '')).replace(/[\s-]/g, '');
    if (String(data.get('name')).trim().length < 3) return showError('لطفاً نام و نام خانوادگی را وارد کنید.');
    if (!/^09\d{9}$/.test(phone)) return showError('شماره موبایل معتبر وارد کنید؛ مانند ۰۹۱۲۳۴۵۶۷۸۹.');
    if (!data.get('date') || !data.get('time')) return showError('تاریخ و ساعت پیشنهادی را انتخاب کنید.');
    const button = form.querySelector('button[type="submit"]');
    button.disabled = true;
    if (window.GholamiAPI?.configured) {
      window.GholamiAPI.request('appointments/', { method: 'POST', body: {
        full_name: String(data.get('name')).trim(), phone_number: phone,
        requested_date: data.get('date'), requested_time: data.get('time'), description: data.get('note') || '',
      } }).then(response => {
        showSuccess(response.tracking_code, response.status_label || 'در انتظار بررسی', false);
        button.textContent = 'درخواست ثبت شد ✓';
      }).catch(error => {
        button.disabled = false;
        showError(error.message || 'ثبت درخواست انجام نشد. دوباره تلاش کنید.');
      });
      return;
    }

    const trackingCode = `GH-${Math.random().toString(10).slice(2, 8)}`;
    const record = { name: String(data.get('name')).trim(), phone, date: data.get('date'), time: data.get('time'), note: data.get('note'), trackingCode, status: 'در انتظار بررسی' };
    try {
      const stored = JSON.parse(localStorage.getItem('gholami-demo-appointments') || '[]');
      const requests = Array.isArray(stored) ? stored : [];
      requests.push(record); localStorage.setItem('gholami-demo-appointments', JSON.stringify(requests));
    } catch (_) { /* Demo confirmation still works when storage is unavailable. */ }
    showSuccess(trackingCode, 'در انتظار بررسی', true);
    button.textContent = 'درخواست ثبت شد ✓';

    function showSuccess(code, statusLabel, demo) {
      result.hidden = false;
      result.style.background = ''; result.style.color = '';
      const message = demo ? 'درخواست در نسخهٔ نمایشی ثبت شد.' : 'درخواست شما ثبت شد؛ نتیجه پس از بررسی دفترخانه اعلام می‌شود.';
      result.innerHTML = `${message}<br>وضعیت: ${statusLabel}<br>کد پیگیری: <strong dir="ltr">${code}</strong><br><small>${demo ? 'این درخواست فقط در همین مرورگر ذخیره شده و به دفترخانه ارسال نشده است.' : 'برای پیگیری، کد و شماره موبایل را نگه دارید. درخواست Pending به معنی رزرو قطعی نیست.'}</small>`;
      result.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  });
  function showError(message) { result.hidden = false; result.style.background = '#fff1f0'; result.style.color = '#9b3434'; result.textContent = message; }
})();

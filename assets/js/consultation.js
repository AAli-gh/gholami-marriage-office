(() => {
  const config = window.OFFICE_CONFIG || {};
  const rawApiBase = String(config.apiBaseUrl || "").trim();
  const digitsToLatin = value => String(value).replace(/[۰-۹]/g, digit => "۰۱۲۳۴۵۶۷۸۹".indexOf(digit)).replace(/[٠-٩]/g, digit => "٠١٢٣٤٥٦٧٨٩".indexOf(digit));
  let apiBase = "";
  let configError = false;

  if (rawApiBase) {
    try {
      const url = new URL(rawApiBase);
      const localHttp = url.protocol === "http:" && ["localhost", "127.0.0.1", "::1"].includes(url.hostname) && location.protocol === "http:";
      if (url.protocol !== "https:" && !localHttp) throw new Error("HTTPS required");
      apiBase = url.href.replace(/\/+$/, "");
    } catch {
      configError = true;
    }
  }

  const integrated = Boolean(apiBase) && !configError;
  document.querySelectorAll("[data-consultation-mode]").forEach(element => {
    element.textContent = configError
      ? "اتصال API امن تنظیم نشده است؛ فرم درخواست را ارسال نمی‌کند."
      : integrated
        ? "درخواست فقط پس از موافقت شما ارسال می‌شود. از نوشتن شرح محرمانهٔ پرونده یا فرستادن مدرک خودداری کنید."
        : "نسخهٔ نمایشی فعال است؛ فرم ورودی را بررسی می‌کند اما اطلاعات را ارسال یا ذخیره نمی‌کند. اطلاعات واقعی وارد نکنید.";
  });
  document.querySelectorAll("[data-consultation-heading]").forEach(element => {
    element.textContent = integrated ? "پیش از ارسال" : "نسخهٔ نمایشی";
  });
  document.querySelectorAll("[data-demo-only]").forEach(element => { element.hidden = integrated || configError; });
  document.querySelectorAll("[data-api-consent]").forEach(element => {
    element.hidden = !integrated;
    const checkbox = element.querySelector('input[name="consent"]');
    if (checkbox) checkbox.required = integrated;
  });
  document.querySelectorAll("[data-submit-copy]").forEach(element => {
    element.textContent = integrated ? "ارسال امن درخواست" : "بررسی فرم نمایشی";
  });

  const getField = (form, name) => form.querySelector(`[name="${name}"]`);
  async function fetchJSON(url, options = {}) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 12000);
    try {
      return await fetch(url, { ...options, signal: controller.signal, cache: "no-store" });
    } finally {
      clearTimeout(timer);
    }
  }

  async function sendRequest(payload) {
    const csrfResponse = await fetchJSON(`${apiBase}/csrf/`, {
      credentials: "include",
      headers: { Accept: "application/json" },
    });
    const csrfData = await csrfResponse.json().catch(() => ({}));
    if (!csrfResponse.ok || !csrfData.csrfToken) throw new Error("csrf");
    const response = await fetchJSON(`${apiBase}/consultations/`, {
      method: "POST",
      credentials: "include",
      headers: { Accept: "application/json", "Content-Type": "application/json", "X-CSRFToken": csrfData.csrfToken },
      body: JSON.stringify(payload),
    });
    if (!response.ok) throw new Error(response.status === 429 ? "rate-limit" : "request");
    return response.json();
  }

  document.querySelectorAll("form[data-consultation-form]").forEach(form => {
    const button = form.querySelector("[data-consultation-submit]");
    if (!button) return;
    button.addEventListener("click", event => {
      event.preventDefault();
      form.requestSubmit();
    });
    form.addEventListener("submit", async event => {
    event.preventDefault();
    const result = document.getElementById(form?.id === "home-consultation-form" ? "home-consultation-result" : "page-consultation-result");
    if (!form || !result) return;
    const name = getField(form, "name");
    const phone = getField(form, "phone");
    const topic = getField(form, "topic");
    const consent = getField(form, "consent");
    if (!name.value.trim()) { name.setCustomValidity("نام را وارد کنید."); name.reportValidity(); name.setCustomValidity(""); return; }
    let normalizedPhone = digitsToLatin(phone.value).replace(/[\s()-]/g, "");
    if (normalizedPhone.startsWith("+98")) normalizedPhone = `0${normalizedPhone.slice(3)}`;
    else if (normalizedPhone.startsWith("0098")) normalizedPhone = `0${normalizedPhone.slice(4)}`;
    if (!/^09\d{9}$/.test(normalizedPhone)) { phone.setCustomValidity("شماره موبایل ایران را بررسی کنید."); phone.reportValidity(); phone.setCustomValidity(""); return; }
    if (!topic.value) { topic.reportValidity(); return; }
    if (configError) {
      result.textContent = "اتصال API فقط با نشانی HTTPS امن فعال می‌شود. در حال حاضر اطلاعات ارسال نشد.";
      result.hidden = false;
      return;
    }
    if (integrated && !consent?.checked) {
      consent?.setCustomValidity("برای ارسال درخواست، موافقت با استفاده از اطلاعات تماس لازم است.");
      consent?.reportValidity();
      consent?.setCustomValidity("");
      return;
    }

    if (!integrated) {
      result.textContent = "اطلاعات فرم بررسی شد؛ نسخهٔ نمایشی چیزی به دفتر ارسال نمی‌کند و در مرورگر ذخیره نمی‌کند.";
      result.hidden = false;
      return;
    }

    const originalDisabled = button.disabled;
    button.disabled = true;
    result.hidden = true;
    try {
      await sendRequest({
        full_name: name.value.trim(),
        phone_number: normalizedPhone,
        topic: topic.value,
        message: getField(form, "message")?.value.trim() || "",
        consent: true,
      });
      result.textContent = "درخواست ثبت شد. ثبت درخواست به معنی تأیید موضوع یا قبول وکالت نیست.";
      result.hidden = false;
      form.querySelectorAll('input:not([type="checkbox"]), textarea').forEach(field => { field.value = ""; });
      topic.value = "";
      if (consent) consent.checked = false;
    } catch (error) {
      result.textContent = error.message === "rate-limit"
        ? "تعداد درخواست‌ها زیاد است؛ کمی بعد دوباره تلاش کنید."
        : "پاسخ سرور دریافت نشد. ممکن است درخواست ثبت شده باشد؛ برای جلوگیری از تکرار، پیش از ارسال دوباره با دفتر هماهنگ کنید.";
      result.hidden = false;
    } finally {
      button.disabled = originalDisabled;
    }
    });
  });

  const topic = new URLSearchParams(location.search).get("topic");
  if (topic) {
    const select = document.querySelector('#page-consultation-form [name="topic"]');
    if (select && [...select.options].some(option => option.value === topic)) select.value = topic;
  }
})();

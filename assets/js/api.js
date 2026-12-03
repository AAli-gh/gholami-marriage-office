(() => {
  const meta = document.querySelector('meta[name="api-base"]');
  const pageHostIsDemo = /(^|\.)github\.io$/i.test(window.location.hostname);
  const configuredBase = pageHostIsDemo ? "" : (meta?.content.trim().replace(/\/$/, "") || "");
  let csrfTokenPromise;

  class APIError extends Error {
    constructor(message, status = 0, payload = null) {
      super(message); this.name = "APIError"; this.status = status; this.payload = payload;
    }
  }

  async function csrfToken() {
    if (!csrfTokenPromise) {
      csrfTokenPromise = fetch(`${configuredBase}/csrf/`, { credentials: "include", headers: { Accept: "application/json" } })
        .then(async response => {
          const data = await response.json().catch(() => ({}));
          if (!response.ok || !data.csrfToken) throw new APIError("توکن امنیتی دریافت نشد.", response.status, data);
          return data.csrfToken;
        }).catch(error => { csrfTokenPromise = null; throw error; });
    }
    return csrfTokenPromise;
  }

  async function request(path, options = {}) {
    if (!configuredBase) throw new APIError("API برای این سایت پیکربندی نشده است.", 0);
    const method = (options.method || "GET").toUpperCase();
    const headers = new Headers(options.headers || {});
    headers.set("Accept", "application/json");
    const init = { ...options, method, headers, credentials: "include" };
    if (options.body && typeof options.body !== "string") {
      headers.set("Content-Type", "application/json"); init.body = JSON.stringify(options.body);
    }
    if (!["GET", "HEAD", "OPTIONS"].includes(method)) headers.set("X-CSRFToken", await csrfToken());
    let response;
    try { response = await fetch(`${configuredBase}/${path.replace(/^\//, "")}`, init); }
    catch (error) { throw new APIError("ارتباط با سرور برقرار نشد.", 0, error); }
    const payload = await response.json().catch(() => null);
    if (!response.ok) {
      const detail = payload?.detail || Object.values(payload || {}).flat().find(value => typeof value === "string");
      throw new APIError(detail || "درخواست با خطا روبه‌رو شد.", response.status, payload);
    }
    return payload;
  }

  window.GholamiAPI = { configured: Boolean(configuredBase), base: configuredBase, request, APIError };
})();

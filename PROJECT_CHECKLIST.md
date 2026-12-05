# چک‌لیست امنیت و تکمیل Backend

## کنترل‌های پیاده‌شده
- [x] احراز هویت پیش‌فرض برای APIها؛ public access فقط با مجوز صریح.
- [x] مجوز نقش مدیر و مجوز مدل برای دسترسی کارکنان به اطلاعات تماس نوبت/مشاوره.
- [x] CSRF برای ایجاد عمومی و عملیات تغییردهنده، session/CSRF cookie امن در production.
- [x] نرخ درخواست برای endpointهای عمومی و عملیات کارکنان.
- [x] JSON-only API و سقف اندازهٔ درخواست.
- [x] رد کلید ضعیف، میزبان/CORS wildcard، redirect/cookie ناامن در production.
- [x] درخواست مشاوره با consent صریح، اعتبارسنجی ورودی، پاسخ بدون PII، عدم دسترسی عمومی به داده، محدودیت وضعیت و audit بدون متن خصوصی.
- [x] آزمون‌های دسترسی، CORS، CSRF، نرخ، حریم پاسخ و ورودی نامعتبر.

## بررسی‌های اجراشده
- [x] تست Backend با SQLite آزمایشی.
- [x] Django system check و migration check.
- [x] Bandit و pip-audit.
- [x] `check --deploy`؛ فقط هشدارهای domain-dependent برای HSTS subdomains/preload مانده‌اند.

## پیش از production
- [ ] تنظیم API HTTPS، CORS/CSRF origins و مجوز کارکنان.
- [ ] تصمیم دربارهٔ retention و پاک‌سازی داده‌های شخصی.
- [ ] اجرای migration در پایگاه دادهٔ مقصد و آزمون در PostgreSQL واقعی.
- [ ] اجرای Redis مشترک و محدودیت لبه/WAF.
- [ ] تنظیم trusted reverse proxy، TLS، backup و alerting.
- [ ] ارزیابی نفوذ مستقل و تأیید نهایی متن حریم خصوصی توسط مسئول دفتر.

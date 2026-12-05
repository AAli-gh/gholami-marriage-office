# کارهای لازم پیش از انتشار

1. تعیین نشانی HTTPS API و دامنه/مبدأ دقیق Frontend؛ تنظیم `assets/js/site-config.js` و CORS/CSRF.
2. تعیین کارکنان مجاز به خواندن درخواست‌ها و اعطای مجوزهای Django فقط به افراد نیازمند.
3. تصویب سیاست نگهداری/حذف، backup و دسترسی به اطلاعات تماس؛ بررسی متن consent/privacy توسط مسئول دفتر.
4. استقرار Redis مشترک، PostgreSQL و TLS reverse proxy؛ اجرای migrations در staging و تست هم‌زمانی روی PostgreSQL.
5. اجرای `python manage.py check --deploy`, تست‌ها، Bandit و pip-audit در pipeline مقصد.
6. در صورت اطمینان از HTTPS تمام subdomains، بازبینی HSTS include-subdomains/preload؛ این گزینه‌ها اکنون عمداً خاموش‌اند.
7. اجرای penetration test مستقل، پایش rate-limit و خطاها، و تأیید اطلاعات رسمی/محتوای حقوقی.

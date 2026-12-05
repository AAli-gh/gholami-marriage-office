# API v1

Base path: `/api/v1/`. Responses are JSON. Public date fields accept ISO `YYYY-MM-DD` in either the Gregorian calendar or the Jalali calendar (years below 1700 are treated as Jalali); date responses are Jalali ISO strings. Times use `HH:MM` in Asia/Tehran local time.

## Public endpoints

### `POST /consultations/`

Creates an intake request after explicit `consent: true`. Accepted fields are `full_name`, Iranian `phone_number`, one of the configured `topic` values, and an optional `message` limited to 1,000 characters. The endpoint requires a CSRF token and is throttled at 3 requests per hour per client key. It returns only a random request ID, pending status, and timestamp. There is no public read, lookup, or update endpoint for intake records. Visitors should not send confidential case narratives or identity documents through this form.

### `POST /appointments/`

Create a pending request without a visitor account. The requested date and time must match an open working slot and fall within the configured booking window. Pending requests do not reserve the slot.

```json
{
  "full_name": "نام مراجعه‌کننده",
  "phone_number": "09123456789",
  "requested_date": "1405-08-30",
  "requested_time": "09:00",
  "description": ""
}
```

Returns `201` with only the tracking code, state, state label, and creation time. Keep the tracking code private.

### `POST /appointments/track/`

Body: `{"tracking_code":"GH-…","phone_number":"09123456789"}`. Both values must match. A successful response contains the state and requested/confirmed date and time only; it never returns the visitor's name, phone, description, or staff note. Unknown and mismatched values return the same `404` response.

### `POST /appointments/cancel/`

Uses the same code and phone pair. Only pending or approved requests can be cancelled.

### `GET /appointments/available-slots/?date=1405-08-30`

Returns only slots configured in Admin under Office → Working Hours, inside the booking window, not on a closure date, and not already approved/completed.

### `GET /services/`, `/documents/`, `/faqs/`, `/office/`

Public content endpoints. Documents appear only after a staff member marks them published and verified. Verification date and source link are returned with each published document.

## Staff endpoints

Staff sign in at Django Admin `/admin/login/`; public visitor registration does not exist. `django-axes` locks repeated failed logins. `GET /api/v1/csrf/` returns a CSRF token and sets the CSRF cookie. `GET /api/v1/staff/session/` reports the current staff role; `POST /api/v1/staff/logout/` ends that session.

- `GET /api/v1/admin/appointments/` is available to active internal staff. Supports `status`, `requested_date`, `created_after`, `created_before`, `page`, `ordering`.
- `PATCH /api/v1/admin/appointments/{uuid}/` is manager-only. Example: `{"status":"approved"}` defaults the confirmed slot to the requested date/time. A manager may pass a different `confirmed_date` and `confirmed_time` together. Allowed state transitions are enforced.
- Approval runs in a transaction, locks a persistent row for the target slot, rechecks the office schedule, and is backed by a conditional unique database constraint on approved/completed slots. Conflicts return `409`.
- Status changes are recorded in the append-only Audit Events table without copying visitor contact details into the audit payload.
- SMS delivery is dispatched after database commit through an adapter class configured by `SMS_BACKEND`. The example has no gateway or credentials, so messages are recorded as skipped rather than pretending they were sent.
- `GET /api/v1/admin/consultations/` requires an active staff account with the consultation view permission (or manager role). `PATCH /api/v1/admin/consultations/{uuid}/` is manager-only and permits pending → contacted/closed and contacted → closed transitions. Contact data is returned only to this authenticated endpoint; status changes are audited without copying the message or phone into the audit payload.

## CSRF and cross-origin setup

Unsafe endpoints require a CSRF token. The site JavaScript reads its API root from `<meta name="api-base" content="https://api.example.test/api/v1">`, obtains a token first, then sends `X-CSRFToken` with credentials. Set only the exact frontend origins in both `DJANGO_CORS_ALLOWED_ORIGINS` and `DJANGO_CSRF_TRUSTED_ORIGINS`. For a cross-site frontend such as GitHub Pages, use HTTPS and configure `DJANGO_SECURE_COOKIES=True` and `DJANGO_SESSION_COOKIE_SAMESITE=None`; production may also require proxy-specific `SECURE_PROXY_SSL_HEADER` configuration.

The DRF throttles provide application-level limits. Use Redis (`REDIS_URL`) so limits are shared between workers, and configure edge/proxy limits as a second layer. The built-in DRF throttle uses cache operations that can be fuzzy under concurrency; it is not a replacement for an edge WAF or denial-of-service protection.

## Production security baseline

- `DJANGO_DEBUG=False` requires a unique `DJANGO_SECRET_KEY` with at least 50 characters, an explicit non-wildcard `DJANGO_ALLOWED_HOSTS`, and shared `REDIS_URL`. Generate a secret with `python -c "import secrets; print(secrets.token_urlsafe(64))"`; do not commit it.
- Production requires PostgreSQL, explicit database name/user/password/host, and TLS (`DB_SSLMODE=verify-full` by default; configure a CA path with `DB_SSLROOTCERT` when needed). SQLite is for local work and isolated tests only.
- Production startup requires HTTPS redirection, secure session and CSRF cookies, and positive HSTS (default one year). Only enable `DJANGO_HSTS_INCLUDE_SUBDOMAINS` or preload after confirming every affected hostname is HTTPS-only; these settings can lock visitors out of insecure subdomains.
- Behind a TLS-terminating reverse proxy, set `DJANGO_TRUST_X_FORWARDED_PROTO=True` only when that trusted proxy removes client-supplied `X-Forwarded-Proto` and writes the actual scheme. Do not trust this header from direct clients.
- CORS credentials are off by default. If cross-origin session authentication is required, set credentials on and list exact HTTPS origins; never use wildcard hosts or origins. For cross-site cookies, set both SameSite variables to `None` and keep secure cookies enabled.
- API views default to authenticated access; each intentionally public endpoint opts into `AllowAny`. The API accepts JSON only, applies scoped read/write throttles, limits request body size, and returns JSON rather than the browsable API.
- Grant `appointments.view_appointment` and `consultations.view_consultationrequest` only to personnel who need access to contact data. Manager role can read and update these records. The Django admin and API both enforce these gates.
- Run `python manage.py check --deploy` with the production environment before deployment. Warnings about HSTS subdomains/preload are deliberate until the domain and all subdomains are confirmed.
- Run tests and dependency/security scanners from CI. DRF throttles are application-level controls; retain reverse-proxy/WAF rate limits for volumetric and distributed traffic.
- Configure the static frontend API URL in `assets/js/site-config.js` only after deploying an HTTPS API. With the default empty URL, both forms remain local demos and transmit nothing. Cross-origin session requests require the exact frontend origin in CORS and CSRF settings, credentials enabled, and secure `SameSite=None` cookies.

## Initial setup

1. Create and activate a Python 3.11+ virtual environment at the repository root, then run `pip install -r backend/requirements.txt`.
2. Copy `backend/.env.example` to `backend/.env`, set a unique `DJANGO_SECRET_KEY`, and provide PostgreSQL connection values. For a local SQLite-only run, change `DB_ENGINE=sqlite`.
3. From `backend/`, run `python manage.py migrate`, then `python manage.py createsuperuser`.
4. Start the API on `127.0.0.1:8001` and serve the static frontend on `localhost:8000`. Configure the frontend `api-base` meta tags as `http://localhost:8001/api/v1` for local use.
5. Sign in at `/admin/`; configure the office profile and working hours before accepting requests. Add services/FAQs as needed. Publish legal-document guidance only after verifying it against an official source.
6. In production set a shared `REDIS_URL`, then set the frontend `api-base` meta tag to the deployed API root and configure matching CORS/CSRF origins.

Run tests with `python -m pytest` from `backend/`; `pytest.ini` selects an isolated SQLite test database. PostgreSQL remains the required production database. In PostgreSQL CI, set both `DB_ENGINE=postgres` with the service connection variables and `TEST_DB_ENGINE=postgres` to run the suite against PostgreSQL and exercise row locks there.

> **وضعیت فعلی فرانت‌اند:** صفحات استاتیک فعلی دفتر وکالت به این API متصل نیستند. فرم مشاورهٔ جدید فقط اعتبارسنجی محلی دارد و داده‌ای ارسال یا ذخیره نمی‌کند. endpointهای نوبت و محتوای توصیف‌شده در این سند از Backend قدیمی مخزن هستند و تا بازبینی نیازها نباید در رابط فعلی فعال شوند.

## Production security checklist

### Environment
- Set `DJANGO_ENV=production`
- Set `DJANGO_DEBUG=false`
- Set a strong `DJANGO_SECRET_KEY` (no defaults)
- Set `DJANGO_ALLOWED_HOSTS` to your domain(s)
- Set `CORS_ALLOWED_ORIGINS` and `DJANGO_CSRF_TRUSTED_ORIGINS` to your frontend origin(s)
- If behind a proxy / load balancer: set `DJANGO_BEHIND_PROXY=true`

### HTTPS
- Terminate TLS at your reverse proxy (nginx/traefik/cloudflare)
- Keep `SECURE_SSL_REDIRECT=true` in prod
- Enable HSTS (`SECURE_HSTS_SECONDS` > 0) only after confirming HTTPS works everywhere

### Auth & API
- DRF default permissions are hardened (`IsAuthenticatedOrReadOnly`)
- Throttling enabled (tune `DRF_THROTTLE_*`)
- Keep admin (`/admin/`) behind VPN / IP allowlist if possible

### Uploads
- Upload size limited by Django settings
- Images are validated by Pillow verify (type + basic integrity)

### Logs
- Review logs for auth failures / suspicious traffic
- Consider adding centralized logging in production

### Headers
- CSP enabled in production (`django-csp`)
- Additional headers middleware enabled

---

## Результаты аудита безопасности (2026-07)

Проведён в рамках доработки Telegram-регистрации. Кратко:

- **Секреты только в окружении.** `DJANGO_SECRET_KEY`, `TELEGRAM_BOT_TOKEN`,
  `TELEGRAM_WEBHOOK_SECRET`, пароли БД/почты читаются через `os.environ` /
  `.env` (python-dotenv). Хардкода секретов в коде нет; единственный дефолт —
  `django-insecure-dev-only`, применяется только вне продакшена, а в prod
  отсутствие `DJANGO_SECRET_KEY` вызывает `RuntimeError`.
- **`.env` в `.gitignore`.** В репозитории только `*.env.example` (плейсхолдеры),
  реальные `.env` не отслеживаются (`git check-ignore kofeinya_backend/.env`).
- **Продакшен-настройки.** `DEBUG=false` в prod; `ALLOWED_HOSTS`,
  `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS` обязательны в prod (иначе
  `RuntimeError`); за прокси включаются `SECURE_PROXY_SSL_HEADER` и
  `USE_X_FORWARDED_HOST`; HSTS/SSL-redirect/secure-cookies включены.
- **Telegram webhook.** Секрет проверяется через `secrets.compare_digest`
  (и по сегменту URL, и по заголовку `X-Telegram-Bot-Api-Secret-Token`);
  неверный секрет → `403`.
- **Throttling.** `AuthEndpointThrottle` (20/min по IP) применён ко всем
  auth-эндпоинтам (register, login, telegram initiate/complete, change/verify,
  password-reset); глобально — anon 120/min, user 600/min.
- **Пароли и дубли.** Минимум 8 символов (валидатор + проверки во вьюхах);
  повторная регистрация по одному номеру телефона блокируется на initiate и
  complete.
- **`python manage.py check --deploy`.** С продакшен-переменными —
  `System check identified no issues`. Предупреждения появляются только в dev
  (DEBUG/insecure key), что ожидаемо.


# James May

Self-hosted fordons- och bränsleloggare. Egen variant av
[hammond](https://github.com/akhilrex/hammond), byggd i FastAPI + HTMX med
live-kameraskanning av pumpskärm, kvitto och odometer via Claude Vision.

## Funktioner

- Flera bilar, flera användarkonton (två personer kan dela bil)
- Tankningar och övriga utgifter med förbruknings- och kostnadsberäkning
- Formaliserade bränsletyper och grader (Bensin 95/98, Diesel, E85, HVO ...)
- Bensinmackar via telefonens GPS
- Live-kameraskanning (pump, kvitto, odometer) som fyller i formulär automatiskt
- QR-kod per bil för snabb inloggning vid tankning

## Stack

Python 3.12 + FastAPI, SQLite via SQLModel, Jinja2 + HTMX + Bootstrap 5,
Claude Vision för skanning. Ingen bundler, ingen Redis.

## Köra lokalt

```bash
cp .env.example .env        # fyll i SESSION_SECRET, ev. ANTHROPIC_API_KEY
uv venv && uv pip install -e .
uv run uvicorn app.main:app --reload --port 8000
```

Initial admin skapas från `INITIAL_ADMIN_*` i `.env` vid första uppstart.
CLI: `uv run james-may --help` (init-db, reset-db, create-user).

## Kameraskanning kräver HTTPS

`navigator.mediaDevices.getUserMedia` fungerar bara i secure context
(HTTPS eller `localhost`). På telefon över rå Tailscale-IP utan TLS ger
webbläsaren **ingen** kameraåtkomst. Servera via Caddy med cert (eller
`mkcert` lokalt) för att testa skanningen på mobil.

## Deployment

Docker + docker-compose, Caddy som reverse proxy med auto-TLS. Se `docker-compose.yml`.

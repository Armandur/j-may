# CLAUDE.md - James May

Fordons- och bränsleloggare. Egen variant av hammond
(github.com/akhilrex/hammond, ursprungligen Go + Vue), omskriven i Rasmus
FastAPI-stack med live-kameraskanning som det nya kärnvärdet.

## Stack

- Python 3.12 + FastAPI (uvicorn), `uv` för deps
- SQLite via **SQLModel**, `init_db()` i `app/db.py` med `create_all()` +
  ALTER-guards (`_ensure_column_guards`). Ingen Alembic.
- Jinja2 + **HTMX** + Bootstrap 5 + minimal vanilla JS. Statiska filer i
  `app/static/`, ingen bundler, ingen CDN i runtime.
- Auth: egen userhantering, bcrypt (`app/auth.py`), Starlette
  `SessionMiddleware`, CSRF på alla POST (`app/deps.py: verify_csrf`).
- **Claude Vision** för skanning (`app/services/vision.py`), `tool_use` med
  schema byggt dynamiskt från DB-rader (bränslegrader). API-nyckel/modell
  från env eller AppSetting. Inget Redis/arq - skanning är ett synkront anrop.

## Filstruktur

```
app/
  main.py            # app, lifespan, middleware, router-registrering
  config.py          # env via pydantic-settings
  db.py              # engine, init_db(), ALTER-guards, reset_db()
  auth.py            # bcrypt, create_user, get_user_by_username, PIN
  deps.py            # get_session, current_user, require_auth/admin, verify_csrf
  templates_setup.py # render()-helper + flash
  middleware.py      # CSRF-token i session
  logging_setup.py   # loguru
  seed.py            # initial admin från INITIAL_ADMIN_*
  cli.py             # typer: init-db, reset-db, create-user
  models/            # enums.py + en fil per domän (SQLModel-tabeller)
  routes/            # en fil per domän
  services/          # vision, stations, reports
  templates/         # base.html, _macros.html, per domän
  static/            # bootstrap, htmx, css/app.css, js/utils.js, js/scanner.js
```

## Designbeslut

- **Enums** lagras som strängar (`StrEnum` + `sa_type=String`), inte hammonds
  int-enums. Se `app/models/enums.py`.
- **Bränsletyper** är tvånivå och DB-baserade (FuelType -> FuelSubType), inte
  fritext som i hammond. Vision-schemat byggs från FuelSubType-raderna så
  Claudes tillåtna grader alltid matchar admin-listan.
- **Bensinmackar** börjar användardefinierade (GPS + namn). OSM-matchning
  (Overpass `amenity=fuel`) är en senare fas; `osm_id` finns redan i modellen.
- **QR-inloggning** till specifik bil ger en snävt scopad session (bara logga
  tankning/utgift för den bilen), inte full kontoåtkomst. Bygger på
  VehicleAccessToken. En utskriven QR är en bearer-token - revokerbar per bil.

## Kameraskanning kräver secure context

`getUserMedia` fungerar bara på HTTPS eller localhost. Test på mobil kräver
TLS (Caddy-cert / mkcert) - rå Tailscale-IP utan TLS ger ingen kameraåtkomst.
Tre skanningslägen, alla med samma live-kamera + auto-fångst vid stabil bild:
**pump** (liter, pris/enhet, total, grad), **kvitto** (kostnad + mängd),
**odometer** (mätarställning). Skanning fyller i ett redigerbart formulär -
sparas aldrig automatiskt utan bekräftelse.

## Köra dev-servern

Rasmus kör uvicorn själv i en tmux-panel mot `dev.log`. Claude startar inte
servern - verifiera med importtest + Jinja-test, granska dev.log:

```bash
uv run python -c "from app.main import app; print('OK')"
uv run python -c "from jinja2 import Environment, FileSystemLoader; \
  e=Environment(loader=FileSystemLoader('app/templates')); \
  [e.get_template(t) for t in ['base.html']]; print('OK')"
```

## Miljövariabler

Se `.env.example`. Viktiga: `SESSION_SECRET`, `DATABASE_PATH`, `UPLOADS_PATH`,
`ANTHROPIC_API_KEY`, `CLAUDE_MODEL`, `INITIAL_ADMIN_USERNAME/PASSWORD`.

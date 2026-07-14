# Finance — Arquitectura (Fase 0)

Decisiones tomadas: **FastAPI + React**, **multiusuario**, **multimoneda**, **despliegue en nube gratuita**.

## 1. Stack

| Capa | Tecnología | Por qué |
|---|---|---|
| Backend | Python 3.12 + FastAPI | Async, tipado con Pydantic, y Python facilita las fases 5–6 (OCR, importadores, IA) sin cambiar de lenguaje |
| ORM / migraciones | SQLAlchemy 2 + Alembic | Estándar de facto en FastAPI |
| Base de datos | PostgreSQL (Neon, capa gratuita) | Postgres gestionado gratis, sin servidor que mantener |
| Frontend | React + Vite + TypeScript | SPA simple; TanStack Query para datos, Tailwind para estilos |
| Auth | JWT propio (access + refresh) con `pyjwt` + `argon2` | Suficiente para multiusuario; sin proveedor externo |
| Despliegue | Vercel (frontend) + Render/Railway (API) + Neon (DB) | Todo en capas gratuitas |
| CI | GitHub Actions: lint (ruff, eslint) + tests (pytest) | Mínimo útil |

**Pospuesto deliberadamente** (estaba en Fases.md, se agrega cuando su fase lo exija):

- **Redis** — no hay colas ni caché que lo necesiten hasta fase 5 (recordatorios/jobs). Mientras tanto, nada.
- **MinIO** — no hay archivos hasta fase 5 (importar PDF/CSV). Cuando llegue, usar Cloudflare R2 o Supabase Storage (gratis), no MinIO autogestionado.
- **Docker Compose** — solo para desarrollo local de Postgres si no se usa Neon directo; los servicios gratuitos despliegan desde el repo sin Docker.

## 2. Arquitectura general

Monolito API REST + SPA. Dos deploys, un repositorio (monorepo):

```
Finance/
├── backend/          # FastAPI
│   ├── app/
│   │   ├── main.py
│   │   ├── core/         # config, db, seguridad (JWT, hashing)
│   │   └── modules/      # un paquete por módulo de dominio
│   │       ├── users/    #   router.py, models.py, schemas.py, service.py
│   │       ├── accounts/
│   │       ├── categories/
│   │       └── transactions/
│   ├── alembic/
│   └── tests/
├── frontend/         # React + Vite + TS
│   └── src/
│       ├── api/          # cliente HTTP + hooks de TanStack Query
│       ├── pages/
│       └── components/
├── Context.md  Fases.md  ARCHITECTURE.md
```

Regla: **un módulo = un paquete** con su router, modelos, schemas y lógica. Sin capas extra (no repositorios genéricos, no "clean architecture" de 5 anillos) hasta que un módulo lo pida a gritos.

## 3. Modelo de entidades (fases 1–2)

Solo se modela lo que las fases 1–2 necesitan. Las entidades de fase 3 (préstamos, metas, presupuestos, inversiones) se diseñan cuando llegue esa fase.

```
User 1──N Account 1──N Transaction N──1 Category
```

### user
| Campo | Tipo | Nota |
|---|---|---|
| id | uuid pk | |
| email | citext unique | login |
| password_hash | text | argon2 |
| name | text | |
| base_currency | char(3) | moneda de consolidación, ej. COP |
| created_at | timestamptz | |

### account
| Campo | Tipo | Nota |
|---|---|---|
| id | uuid pk | |
| user_id | uuid fk → user | todo dato de dominio cuelga del usuario |
| name | text | "Bancolombia", "Efectivo" |
| type | enum: cash, bank, credit_card, savings, investment | tarjeta de crédito es una cuenta más (fase 3 le agrega campos) |
| currency | char(3) | moneda de la cuenta |
| initial_balance | numeric(18,2) | saldo al crearla |
| is_archived | bool | nunca se borra una cuenta con transacciones |

Saldo actual = `initial_balance + Σ transacciones` (calculado, no almacenado — evita des-sincronización; se materializa solo si el rendimiento lo exige).

### category
| Campo | Tipo | Nota |
|---|---|---|
| id | uuid pk | |
| user_id | uuid fk | cada usuario tiene sus categorías (se siembran por defecto al registrarse) |
| name | text | |
| kind | enum: income, expense | |
| parent_id | uuid fk nullable | un nivel de subcategorías basta |

### transaction
Una sola tabla para ingresos, gastos y transferencias (evita 3 tablas casi idénticas):

| Campo | Tipo | Nota |
|---|---|---|
| id | uuid pk | |
| user_id | uuid fk | |
| account_id | uuid fk → account | cuenta origen |
| kind | enum: income, expense, transfer | |
| amount | numeric(18,2) | siempre positivo; el signo lo da `kind` |
| currency | char(3) | = moneda de la cuenta |
| category_id | uuid fk nullable | null en transferencias |
| transfer_account_id | uuid fk nullable | solo en transferencias: cuenta destino |
| transfer_amount | numeric(18,2) nullable | monto recibido si la cuenta destino tiene otra moneda |
| date | date | |
| description | text | |
| created_at | timestamptz | |

Constraint en DB: `kind='transfer'` ⇔ `transfer_account_id IS NOT NULL` y `category_id IS NULL`.

### exchange_rate (fase 4, documentada ya por ser decisión de diseño)
Los montos **nunca** se convierten al guardar; se guardan en su moneda. La conversión ocurre al reportar, con tasas por fecha (`currency_from, currency_to, date, rate`) obtenidas de una API gratuita (ej. frankfurter.app) y cacheadas en esta tabla.

## 4. API

REST bajo `/api/v1`, JSON, autenticación `Authorization: Bearer <jwt>`.

```
POST /auth/register          POST /auth/login          POST /auth/refresh
GET|POST /accounts           GET|PATCH|DELETE /accounts/{id}
GET|POST /categories         GET|PATCH|DELETE /categories/{id}
GET|POST /transactions       GET|PATCH|DELETE /transactions/{id}
    GET /transactions?account_id=&category_id=&kind=&from=&to=&page=
```

Reglas: filtrado por query params, paginación `page`/`size`, errores como `{"detail": "..."}` (formato nativo de FastAPI). Todo endpoint filtra por el `user_id` del token — aislamiento multiusuario en la capa de servicio, siempre.

## 5. Convenciones

- **Código en inglés, UI en español.** Commits en español está bien.
- Python: `snake_case`, ruff (lint+format), tipado en firmas públicas.
- TypeScript: `camelCase`, ESLint + Prettier.
- Git: `main` protegida + ramas `feat/...`, `fix/...`; conventional commits (`feat:`, `fix:`, `chore:`).
- Migraciones: solo vía Alembic, nunca SQL a mano en producción.
- Tests: pytest en backend por módulo; un test de humo por endpoint como mínimo.
- Dinero: `numeric(18,2)` en DB, `Decimal` en Python, **jamás float**.

## 6. Roadmap (ajustado de Fases.md)

| Fase | Entrega | Notas |
|---|---|---|
| 1 — Infraestructura | Repo GitHub, backend FastAPI "hola mundo" + auth JWT, frontend Vite con login, Neon conectada, deploy en Vercel/Render, CI | Sin Redis, sin MinIO, sin Docker en producción |
| 2 — Módulos principales | accounts, categories, transactions (ingresos/gastos/transferencias) con UI | App funcional |
| 3 — Finanzas avanzadas | tarjetas de crédito, préstamos, ahorros, metas, presupuestos, inversiones, patrimonio | Se modelan sus entidades al iniciar la fase |
| 4 — Analítica | dashboard, gráficas, KPIs, comparativas, reportes + tabla exchange_rate | |
| 5 — Automatización | importar CSV/PDF, OCR, reglas automáticas, recordatorios | Aquí entran storage (R2) y jobs |
| 6 — IA | asistente en lenguaje natural sobre los datos | API de Claude con tool-use sobre la API interna |

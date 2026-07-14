# Finance

Gestor de finanzas personales multiusuario y multimoneda. Visión en [Context.md](Context.md), diseño en [ARCHITECTURE.md](ARCHITECTURE.md), roadmap en [Fases.md](Fases.md).

## Stack

FastAPI + PostgreSQL (backend) · React + Vite + Tailwind (frontend).

## Desarrollo local

Requisitos: Python 3.10+, Node 20+, Docker.

```bash
# 1. Base de datos
docker compose up -d

# 2. Backend (http://localhost:8000, docs en /docs)
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows  ·  source .venv/bin/activate en Linux/Mac
pip install -e ".[dev]"
copy .env.example .env          # cp en Linux/Mac
alembic upgrade head
uvicorn app.main:app --reload

# 3. Frontend (http://localhost:5173)
cd frontend
npm install
npm run dev
```

Tests del backend: `cd backend && pytest`

## Despliegue (capas gratuitas)

Pasos manuales, una sola vez:

1. **GitHub**: crear repo y `git push`.
2. **Neon** (https://neon.tech): crear proyecto Postgres gratis y copiar la connection string.
3. **Render** (https://render.com): nuevo Web Service desde el repo, root `backend/`, build `pip install .`, start `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Variables: `DATABASE_URL` (Neon), `JWT_SECRET` (aleatorio largo), `CORS_ORIGINS` (URL de Vercel).
4. **Vercel** (https://vercel.com): importar el repo, root `frontend/`. Variable: `VITE_API_URL` = URL de Render.

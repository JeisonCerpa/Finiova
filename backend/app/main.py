from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.modules.accounts.router import router as accounts_router
from app.modules.analytics.router import router as analytics_router
from app.modules.budgets.router import router as budgets_router
from app.modules.categories.router import router as categories_router
from app.modules.goals.router import router as goals_router
from app.modules.loans.router import router as loans_router
from app.modules.rates.router import router as rates_router
from app.modules.transactions.router import router as transactions_router
from app.modules.users.router import auth_router, users_router

app = FastAPI(title="Finance API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix="/api/v1")
app.include_router(users_router, prefix="/api/v1")
app.include_router(accounts_router, prefix="/api/v1")
app.include_router(categories_router, prefix="/api/v1")
app.include_router(transactions_router, prefix="/api/v1")
app.include_router(loans_router, prefix="/api/v1")
app.include_router(goals_router, prefix="/api/v1")
app.include_router(budgets_router, prefix="/api/v1")
app.include_router(rates_router, prefix="/api/v1")
app.include_router(analytics_router, prefix="/api/v1")


@app.get("/api/v1/health")
def health():
    return {"status": "ok"}

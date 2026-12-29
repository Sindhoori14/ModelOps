"""API v1 router aggregation."""

from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.datasets import router as datasets_router
from app.api.v1.deployments import router as deployments_router
from app.api.v1.experiments import router as experiments_router
from app.api.v1.exploration import router as exploration_router
from app.api.v1.health import router as health_router
from app.api.v1.models import router as models_router
from app.api.v1.monitoring import router as monitoring_router
from app.api.v1.organizations import router as organizations_router
from app.api.v1.users import router as users_router
from app.api.v1.workspaces import router as workspaces_router

api_router = APIRouter()
api_router.include_router(health_router, tags=["health"])
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(organizations_router)
api_router.include_router(workspaces_router)
api_router.include_router(datasets_router)
api_router.include_router(exploration_router)
api_router.include_router(experiments_router)
api_router.include_router(models_router)
api_router.include_router(deployments_router)
api_router.include_router(monitoring_router)

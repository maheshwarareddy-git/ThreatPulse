from fastapi import APIRouter
from app.api.v1.endpoints import health, scanner, analysis, dashboard, explain, auth, reports, history, schedule, organizations

api_router = APIRouter()
api_router.include_router(health.router, tags=["system"])
api_router.include_router(auth.router, tags=["auth"])
api_router.include_router(scanner.router, tags=["scanner"])
api_router.include_router(analysis.router, tags=["analysis"])
api_router.include_router(dashboard.router, tags=["dashboard"])
api_router.include_router(explain.router, tags=["explain"])
api_router.include_router(reports.router, tags=["reports"])
api_router.include_router(history.router, tags=["history"])
api_router.include_router(schedule.router, tags=["schedule"])
api_router.include_router(organizations.router, prefix="/organizations", tags=["organizations"])

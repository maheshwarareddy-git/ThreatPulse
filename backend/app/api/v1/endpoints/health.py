from fastapi import APIRouter, status
from pydantic import BaseModel

class HealthCheck(BaseModel):
    status: str = "ok"
    version: str = "1.0.0"

router = APIRouter()

@router.get("/health", response_model=HealthCheck, status_code=status.HTTP_200_OK)
async def perform_healthcheck():
    """
    Simple health check to verify the API is running.
    """
    return HealthCheck(status="ok", version="1.0.0")

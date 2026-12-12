
import secrets

from fastapi import Header, HTTPException, status

from app.core.config import settings


def verify_service_key(
    x_service_key: str = Header(..., alias="X-Service-Key"),
):
    if not settings.service_api_key:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Service API key is not configured.",
        )

    if not secrets.compare_digest(
        x_service_key,
        settings.service_api_key,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid service API key.",
        )

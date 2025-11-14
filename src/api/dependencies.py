"""API dependencies for authentication and database access."""

from typing import Annotated

from fastapi import HTTPException, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.settings import settings

security = HTTPBearer()


def verify_admin_token(
    credentials: Annotated[HTTPAuthorizationCredentials, Security(security)],
) -> None:
    """Verify admin token."""
    if credentials.credentials != settings.security.admin_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": {"code": "UNAUTHORIZED", "message": "Invalid admin token"}
            },
        )


def verify_user_or_admin_token(
    credentials: Annotated[HTTPAuthorizationCredentials, Security(security)],
) -> None:
    """Verify user or admin token."""
    if credentials.credentials not in [
        settings.security.admin_token,
        settings.security.user_token,
    ]:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": {"code": "UNAUTHORIZED", "message": "Invalid token"}},
        )

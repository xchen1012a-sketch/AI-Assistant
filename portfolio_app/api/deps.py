from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from portfolio_app.core.db import get_db
from portfolio_app.core.security import get_token_from_header, verify_admin_token


def verify_token(authorization: Annotated[str | None, Header()] = None) -> str:
    """Verify admin token from Authorization header"""
    token = get_token_from_header(authorization)
    
    if not verify_admin_token(token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )
    
    return token


# Type aliases for dependencies
AdminAuth = Annotated[str, Depends(verify_token)]
DBSession = Annotated[Session, Depends(get_db)]

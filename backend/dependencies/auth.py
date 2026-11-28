import secrets

from fastapi import Depends, HTTPException
from fastapi.security import APIKeyHeader

import config

token_header = APIKeyHeader(
    name = "X-Ultron-Token",
    auto_error=False
)

def require_session_token(
    submitted_token: str | None = Depends(token_header)
):
    if submitted_token is None:
        raise HTTPException(
            status_code=401,
            detail="Missing or invalid session token"
        )
        
    if not submitted_token:
        raise HTTPException(
            status_code=401,
            detail="Missing or invalid session token"
        )
    if not secrets.compare_digest(submitted_token, config.SESSION_TOKEN):
        raise HTTPException(
            status_code=401,
            detail="Invalid Session Token"
        )
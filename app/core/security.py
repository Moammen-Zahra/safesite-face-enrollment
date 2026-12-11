from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session
from app.core.config import settings
from app.database.models import Worker
from app.database.session import get_db

bearer = HTTPBearer(auto_error=True)

def get_current_worker(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    db: Session = Depends(get_db),
) -> Worker:
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
        worker_id = payload.get("sub")
        if not worker_id:
            raise ValueError("Missing subject")
    except (JWTError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    worker = db.query(Worker).filter(Worker.worker_id == worker_id).first()
    if worker is None or not worker.is_active:
        raise HTTPException(status_code=401, detail="Worker account is unavailable")
    return worker

import uuid
from typing import Optional
import jwt
from jwt import PyJWKClient, PyJWKClientError
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.database import get_db
from backend.app.core.logging import logger
from backend.app.models.profile import Profile

security = HTTPBearer(auto_error=False)

_jwks_client: Optional[PyJWKClient] = None


def get_jwks_client() -> Optional[PyJWKClient]:
    """Returns a cached PyJWKClient configured with the Supabase JWKS endpoint."""
    global _jwks_client
    if _jwks_client is None:
        supabase_url = settings.SUPABASE_URL.rstrip("/")
        if supabase_url:
            jwks_url = f"{supabase_url}/auth/v1/.well-known/jwks.json"
            _jwks_client = PyJWKClient(jwks_url, cache_jwk_set=True, lifespan=3600)
    return _jwks_client


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db),
) -> Profile:
    """FastAPI dependency that extracts Bearer token, verifies it against
    Supabase JWKS (checking audience 'authenticated' and issuer),
    and returns the authenticated user's Profile."""
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials
    supabase_url = settings.SUPABASE_URL.rstrip("/")

    # If SUPABASE_URL is not set (e.g. offline testing), allow decoding unverified for tests
    if not supabase_url:
        try:
            payload = jwt.decode(token, options={"verify_signature": False})
            sub = payload.get("sub")
            if not sub:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid token: missing sub",
                    headers={"WWW-Authenticate": "Bearer"},
                )
            user_uuid = uuid.UUID(str(sub))
            profile = db.query(Profile).filter(Profile.id == user_uuid).first()
            if not profile:
                profile = Profile(
                    id=user_uuid,
                    email=payload.get("email"),
                    full_name=payload.get("full_name") or "Test User",
                    role=payload.get("role", "user"),
                )
                db.add(profile)
                db.commit()
                db.refresh(profile)
            return profile
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Token verification failed: {str(e)}",
                headers={"WWW-Authenticate": "Bearer"},
            )

    client = get_jwks_client()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Supabase Auth client unavailable",
        )

    try:
        signing_key = client.get_signing_key_from_jwt(token)
        payload = jwt.decode(
            token,
            signing_key.key,
            algorithms=["ES256", "RS256"],
            audience="authenticated",
            issuer=f"{supabase_url}/auth/v1",
            options={"verify_exp": True, "verify_aud": True, "verify_iss": True},
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except (jwt.PyJWTError, PyJWKClientError) as e:
        logger.warning(f"JWT verification failure: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid authentication token: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )

    sub = payload.get("sub")
    if not sub:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload: missing sub",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Enforce verified email constraint on API access
    user_meta = payload.get("user_metadata") or {}
    if payload.get("email_verified") is False or user_meta.get("email_verified") is False:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email not confirmed. Please verify your email before accessing the API.",
        )

    try:
        user_uuid = uuid.UUID(str(sub))
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user ID format in token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    profile = db.query(Profile).filter(Profile.id == user_uuid).first()
    if not profile:
        # Auto-create profile if trigger has not executed yet
        user_meta = payload.get("user_metadata") or {}
        email = payload.get("email")
        full_name = user_meta.get("full_name") or user_meta.get("name")
        profile = Profile(
            id=user_uuid,
            email=email,
            full_name=full_name,
            role="user",
        )
        db.add(profile)
        try:
            db.commit()
            db.refresh(profile)
        except Exception:
            db.rollback()
            profile = db.query(Profile).filter(Profile.id == user_uuid).first()

    return profile


def require_admin(current_user: Profile = Depends(get_current_user)) -> Profile:
    """Dependency verifying that the authenticated user possesses the 'admin' role."""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required",
        )
    return current_user

"""POST /api/auth/login · /refresh · /logout dan GET /api/ops/me (PRD F11)."""

import logging
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.deps import Principal, current_user
from app.auth.security import REFRESH_TTL, decode, hash_password, make_access, make_refresh, verify_password
from app.core.db import get_db
from app.core.kv import get_kv
from app.core.models import User
from app.core.ratelimit import limiter

log = logging.getLogger("auth")
router = APIRouter(tags=["auth"])

MAX_FAILED = 10
LOCK_FOR = timedelta(minutes=15)
COOKIE = "gt_refresh"
# hash dummy supaya waktu respons sama untuk username yang tidak ada
_DUMMY = hash_password(secrets.token_hex(16))


class LoginBody(BaseModel):
    model_config = {"extra": "forbid"}
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


def _set_refresh(resp: Response, token: str) -> None:
    resp.set_cookie(COOKIE, token, max_age=int(REFRESH_TTL.total_seconds()), httponly=True, secure=True,
                    samesite="strict", path="/api/auth")


def _token_payload(user: User) -> dict:
    return {"access_token": make_access(user.id, user.role, list(user.region_scope or [])),
            "token_type": "bearer", "expires_in": 1800, "role": user.role,
            "username": user.username, "region_scope": list(user.region_scope or [])}


@router.post("/api/auth/login")
@limiter.limit("5/minute")
def login(request: Request, response: Response, body: LoginBody, db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    user = db.scalar(select(User).where(User.username == body.username))
    if user and user.locked_until and user.locked_until > now:
        raise HTTPException(status.HTTP_423_LOCKED, "Akun dikunci sementara karena terlalu banyak percobaan")
    ok = verify_password(user.password_hash if user else _DUMMY, body.password)
    if not user or not ok:
        if user:
            user.failed_logins = (user.failed_logins or 0) + 1
            if user.failed_logins >= MAX_FAILED:
                user.locked_until = now + LOCK_FOR
                user.failed_logins = 0
                log.warning("akun %s dikunci 15 menit", user.username)
            db.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Username atau password salah")
    user.failed_logins = 0
    user.locked_until = None
    db.commit()
    refresh, jti = make_refresh(user.id)
    get_kv().set(f"refresh:{jti}", str(user.id), ex=int(REFRESH_TTL.total_seconds()))
    _set_refresh(response, refresh)
    return _token_payload(user)


@router.post("/api/auth/refresh")
@limiter.limit("30/minute")
def refresh(request: Request, response: Response, db: Session = Depends(get_db)):
    tok = request.cookies.get(COOKIE)
    if not tok:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Tidak ada sesi")
    try:
        data = decode(tok, "refresh")
    except jwt.PyJWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sesi tidak sah") from None
    kv = get_kv()
    if not kv.delete(f"refresh:{data['jti']}"):  # rotasi: refresh token hanya sekali pakai
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sesi sudah berakhir")
    user = db.get(User, uuid.UUID(data["sub"]))
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Akun tidak ada")
    new_tok, jti = make_refresh(user.id)
    kv.set(f"refresh:{jti}", str(user.id), ex=int(REFRESH_TTL.total_seconds()))
    _set_refresh(response, new_tok)
    return _token_payload(user)


@router.post("/api/auth/logout", status_code=204)
def logout(request: Request, response: Response):
    tok = request.cookies.get(COOKIE)
    if tok:
        try:
            get_kv().delete(f"refresh:{decode(tok, 'refresh')['jti']}")
        except jwt.PyJWTError:
            pass
    response.delete_cookie(COOKIE, path="/api/auth")
    response.status_code = 204
    return response


@router.get("/api/ops/me")
def me(user: Principal = Depends(current_user), db: Session = Depends(get_db)):
    u = db.get(User, user.id)
    return {"data": {"id": str(user.id), "username": u.username if u else None, "role": user.role,
                     "region_scope": list(user.scope)}, "attribution": None, "simulated": False}

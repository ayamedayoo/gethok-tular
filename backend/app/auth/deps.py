"""Dependency FastAPI untuk RBAC (PRD Lampiran C)."""
from __future__ import annotations

import uuid
from dataclasses import dataclass

import jwt
from fastapi import Depends, HTTPException, Request, status

from app.auth.security import decode


@dataclass(frozen=True)
class Principal:
    id: uuid.UUID
    role: str
    scope: tuple[str, ...]

    def can_access_region(self, region_id: str) -> bool:
        """Operator hanya melihat wilayahnya. Scope kosong = seluruh wilayah (admin/pengamat)."""
        if self.role == "admin" or not self.scope:
            return True
        return any(region_id.startswith(s) for s in self.scope)


def current_user(request: Request) -> Principal:
    auth = request.headers.get("authorization", "")
    if not auth.lower().startswith("bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Perlu login", headers={"WWW-Authenticate": "Bearer"})
    try:
        data = decode(auth[7:].strip(), "access")
    except jwt.PyJWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token tidak sah atau kedaluwarsa",
                            headers={"WWW-Authenticate": "Bearer"}) from None
    return Principal(uuid.UUID(data["sub"]), data["role"], tuple(data.get("scope") or ()))


def require_roles(*roles: str):
    def dep(user: Principal = Depends(current_user)) -> Principal:
        if user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Peran tidak diizinkan untuk aksi ini")
        return user

    return dep


def ensure_region(user: Principal, region_id: str) -> None:
    if not user.can_access_region(region_id):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Wilayah di luar cakupan akun")

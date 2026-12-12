"""Rate limit API kita (slowapi). Publik 60/menit/IP, login 5/menit/IP (PRD Bagian 13)."""
from __future__ import annotations

from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import get_settings


def _storage() -> str:
    st = get_settings()
    return "memory://" if st.app_env == "test" else st.valkey_url


limiter = Limiter(key_func=get_remote_address, default_limits=["60/minute"], storage_uri=_storage(),
                  headers_enabled=False)

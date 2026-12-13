"""Aplikasi FastAPI Gethok Tular."""
from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.alerts.push import broker
from app.api import ops, public
from app.auth import routes as auth_routes
from app.core.config import get_settings
from app.core.envelope import error
from app.core.logging import setup_logging
from app.core.ratelimit import limiter
from app.magma.whitelist import EndpointNotAllowed

log = logging.getLogger("app")

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "X-Frame-Options": "DENY",
    "Permissions-Policy": "geolocation=(self), camera=(self)",
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    st = get_settings()
    broker.bind_loop(asyncio.get_running_loop())
    sch = None
    if st.app_env != "test":
        try:
            from app.core.db import session_scope
            from app.simulation.service import bootstrap_from_env
            with session_scope() as db:
                bootstrap_from_env(db)
        except Exception as exc:  # noqa: BLE001 - jangan gagal start karena DB belum siap
            log.error("bootstrap simulasi gagal: %s", exc)
    if st.scheduler_enabled:
        from app.magma.poller import start_scheduler
        sch = start_scheduler()
    if st.mqtt_enabled:
        from app.mesh.service import start_listener
        start_listener()
    yield
    if sch:
        sch.shutdown(wait=False)


def create_app() -> FastAPI:
    st = get_settings()
    setup_logging()
    app = FastAPI(title="Gethok Tular API", version="1.0.0", lifespan=lifespan,
                  description="Penerus kabar MAGMA Indonesia (PVMBG) sampai ke kecamatan. "
                              "Gethok Tular bukan kanal peringatan resmi PVMBG.",
                  docs_url="/docs" if st.is_dev or st.app_env == "staging" else None, redoc_url=None)
    app.state.limiter = limiter
    app.add_middleware(SlowAPIMiddleware)
    app.add_middleware(CORSMiddleware, allow_origins=[st.frontend_origin], allow_credentials=True,
                       allow_methods=["GET", "POST", "PATCH", "DELETE"], allow_headers=["Authorization", "Content-Type"],
                       expose_headers=["X-Data-Basi", "X-Data-Diambil", "X-Sumber"])

    @app.middleware("http")
    async def headers(request: Request, call_next):
        resp = await call_next(request)
        for k, v in SECURITY_HEADERS.items():
            if k == "Content-Security-Policy" and request.url.path in ("/docs", "/openapi.json"):
                continue
            resp.headers.setdefault(k, v)
        return resp

    @app.exception_handler(HTTPException)
    async def http_exc(_: Request, exc: HTTPException):
        code = {401: "unauthorized", 403: "forbidden", 404: "not_found", 422: "invalid", 423: "locked",
                503: "unavailable"}.get(exc.status_code, "error")
        return JSONResponse(error(code, str(exc.detail)), status_code=exc.status_code, headers=exc.headers)

    @app.exception_handler(RequestValidationError)
    async def val_exc(_: Request, exc: RequestValidationError):
        msg = "; ".join(f"{'.'.join(str(x) for x in e['loc'][1:])}: {e['msg']}" for e in exc.errors())
        return JSONResponse(error("invalid", msg[:500]), status_code=422)

    @app.exception_handler(RateLimitExceeded)
    async def rl_exc(_: Request, exc: RateLimitExceeded):
        return JSONResponse(error("rate_limited", f"Terlalu banyak permintaan ({exc.detail})"), status_code=429)

    @app.exception_handler(EndpointNotAllowed)
    async def wl_exc(_: Request, exc: EndpointNotAllowed):
        log.error("percobaan endpoint MAGMA di luar whitelist: %s", exc)
        return JSONResponse(error("not_allowed", "Endpoint tidak diizinkan"), status_code=400)

    app.include_router(public.router)
    app.include_router(auth_routes.router)
    app.include_router(ops.router)
    _include_optional(app)
    return app


def _include_optional(app: FastAPI) -> None:
    """Router modul anggota lain (evac, mesh) dipasang bila sudah ada."""
    import importlib

    for mod in ("app.evac.routes", "app.mesh.routes", "app.dampak.routes", "app.kanal.routes",
                "app.sains.abu_routes", "app.sains.gempa_routes", "app.sains.helicorder_routes",
                "app.sains.lahar_routes", "app.sains.sar_routes", "app.sains.paparan_routes"):
        try:
            m = importlib.import_module(mod)
        except ModuleNotFoundError:
            continue
        for name in ("router", "public_router", "ops_router", "hook_router"):
            r = getattr(m, name, None)
            if r is not None:
                app.include_router(r)


app = create_app()

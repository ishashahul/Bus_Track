"""
JWT verification middleware — validates Authorization header on protected routes.
"""
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from backend.gateway.core.security import decode_token

# Routes that don't require authentication
PUBLIC_PATHS = {
    "/",
    "/docs",
    "/openapi.json",
    "/redoc",
    "/api/v1/auth/login",
    "/api/v1/auth/register",
    "/api/v1/health",
    "/health",
    "/api/v1/routes",
    "/api/v1/bus/positions",
}


class AuthMiddleware(BaseHTTPMiddleware):
    """
    Middleware that checks JWT on all requests except public paths.
    Note: This is a secondary layer — primary auth is via FastAPI Depends.
    """

    async def dispatch(self, request: Request, call_next):
        path = request.url.path

        # Skip auth for public paths and WebSocket upgrades
        if path in PUBLIC_PATHS or path.startswith("/ws") or request.method == "OPTIONS":
            return await call_next(request)

        # Check Authorization header
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ", 1)[1]
            payload = decode_token(token)
            if payload:
                # Attach user info to request state
                request.state.user = payload
                return await call_next(request)

        # If no valid token and not a public path, let FastAPI deps handle 401
        return await call_next(request)

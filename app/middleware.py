"""Custom middleware: CSRF-token i sessionen + tvingat lösenordsbyte."""

import secrets

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import RedirectResponse
from starlette.types import ASGIApp

# Sidor som är åtkomliga även när lösenordsbyte krävs.
_PW_CHANGE_ALLOWED = ("/change-password", "/logout", "/login")


class EnsureCSRFTokenMiddleware(BaseHTTPMiddleware):
    """Sätt en CSRF-token i sessionen och tvinga lösenordsbyte när det krävs."""

    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):
        if "csrf_token" not in request.session:
            request.session["csrf_token"] = secrets.token_urlsafe(32)

        if request.session.get("pw_change_required"):
            path = request.url.path
            if not path.startswith(("/static", "/healthz")) and path not in _PW_CHANGE_ALLOWED:
                return RedirectResponse("/change-password", status_code=302)

        return await call_next(request)

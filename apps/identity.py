"""Test identity provider for the two in-process ASGI tutorials."""

from dataclasses import dataclass
from secrets import token_urlsafe

from starlette.responses import JSONResponse


@dataclass(frozen=True)
class Member:
    team: str
    account: str
    can_export: bool = False
    is_agent: bool = False
    scheduled: bool = False
    batch_size: int | None = None

    @property
    def principal(self):
        # Tenant IDs and account IDs come from the fixed directory below.
        return f"{self.team}/{self.account}"

    def target(self, operation):
        return {"tenant": self.team, "actor": self.account, "operation": operation}


class Sessions:
    """No login endpoint. Only the local test harness can mint a session."""

    def __init__(self):
        self._sessions = {}

    def issue(self, member):
        header = "Bearer " + token_urlsafe(32)
        self._sessions[header] = member
        return {"Authorization": header}

    def authenticate(self, app):
        async def outer(scope, receive, send):
            if scope["type"] != "http":
                return await app(scope, receive, send)
            values = [
                value.decode("latin1")
                for key, value in scope["headers"]
                if key.lower() == b"authorization"
            ]
            member = self._sessions.get(values[0]) if len(values) == 1 else None
            if member is None:
                reject = JSONResponse({"message": "Sign in first"}, status_code=401)
                return await reject(scope, receive, send)
            # Paxarc sees a server-issued principal. The app still checks
            # permissions independently, including when the guard is in Preview.
            state = {**(scope.get("state") or {}), "member": member}
            return await app({**scope, "state": state}, receive, send)

        return outer

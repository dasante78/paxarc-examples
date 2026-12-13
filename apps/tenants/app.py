"""A small Django ASGI application with shared per-tenant report limits."""

from secrets import token_urlsafe

from django.conf import settings
from django.core.asgi import get_asgi_application
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.http import require_GET
from paxarc import Defense, Policy, wrap_asgi

# Standalone tutorial. In an existing project, retain your settings module.
settings.configure(
    ALLOWED_HOSTS=["testserver"],
    SECRET_KEY=token_urlsafe(48),
    ROOT_URLCONF=__name__,
)

TOTALS = {"cobalt": 41, "amber": 12}


@require_GET
def totals(request):
    member = request.scope["state"]["member"]
    # Derive the team from the authenticated session in every guard mode.
    if member.team not in TOTALS or not member.can_export:
        return JsonResponse({"message": "Forbidden"}, status=403)
    result = JsonResponse({"monthly_total": TOTALS[member.team]})
    result["Cache-Control"] = "no-store"
    return result


@require_GET
def account(request):
    return JsonResponse({"active": True})


urlpatterns = [path("totals", totals), path("account", account)]


def target(scope):
    member = scope["state"]["member"]
    if scope["path"] == "/totals" and scope["method"] == "GET" and member.can_export:
        return member.target("monthly.totals")


def make_worker(path, sessions, mode="protect"):
    store = Defense(path, create=False)
    guarded = wrap_asgi(
        get_asgi_application(),
        Policy(mode=mode, sensitive=("/totals",)),
        principal=lambda scope: scope["state"]["member"].principal,
        defense=store,
        scope=target,
    )
    return sessions.authenticate(guarded), guarded.guard

"""Standalone settings for this example. Keep your own project's settings."""

import os
from secrets import token_urlsafe

from django.conf import settings
from django.core.asgi import get_asgi_application
from django.core.wsgi import get_wsgi_application
from django.http import JsonResponse
from django.urls import path
from paxarc import Policy, wrap_asgi, wrap_wsgi

settings.configure(
    ALLOWED_HOSTS=["localhost", "127.0.0.1", "testserver"],
    ROOT_URLCONF=__name__,
    SECRET_KEY=token_urlsafe(48),
)
policy = Policy(
    mode=os.getenv("PAXARC_MODE", "monitor"),
    limit=2,
    failures=1,
    window=60,
    sensitive=("/report", "/private", "/health"),
)


def record(event):
    print(f"{event.action} {event.reason} HTTP {event.status}", flush=True)


def report(request):
    return JsonResponse({"report": "Fictional weekly totals", "rows": 8})


def private(request):
    return JsonResponse({"message": "Sign in first"}, status=401)


def health(request):
    return JsonResponse({"ok": True})


urlpatterns = [
    path("report", report),
    path("private", private),
    path("health", health),
]

# Choose one wrapper in your real project, according to its server.
app = wrap_asgi(get_asgi_application(), policy, sink=record)
wsgi_app = wrap_wsgi(get_wsgi_application(), policy, sink=record)

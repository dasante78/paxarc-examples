"""One loopback server, one framework, one process."""

import argparse
import sys
from importlib import import_module
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "framework",
        choices=(
            "fastapi",
            "django",
            "django-wsgi",
            "flask",
            "starlette",
            "asgi",
            "wsgi",
        ),
    )
    parser.add_argument("--port", type=int, default=8040)
    args = parser.parse_args()
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    framework = args.framework.removesuffix("-wsgi")
    module = import_module(f"python.{framework}.app")
    host = "127.0.0.1"
    print(f"Open http://{host}:{args.port}/report", flush=True)
    if args.framework in ("django-wsgi", "flask", "wsgi"):
        from wsgiref.simple_server import make_server

        app = module.wsgi_app if args.framework == "django-wsgi" else module.app
        with make_server(host, args.port, app) as server:
            server.serve_forever()
    else:
        import uvicorn

        uvicorn.run(
            module.app, host=host, port=args.port, proxy_headers=False, lifespan="off"
        )


if __name__ == "__main__":
    main()

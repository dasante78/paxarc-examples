FROM python:3.13-slim AS build
WORKDIR /build
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates
COPY requirements.txt .
RUN python -m venv /opt/paxarc && /opt/paxarc/bin/pip install --no-cache-dir -r requirements.txt

FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /demo
COPY --from=build /opt/paxarc /opt/paxarc
COPY python/__init__.py python/__init__.py
COPY python/fastapi/app.py python/fastapi/app.py
USER 10001:10001
EXPOSE 8040
CMD ["/opt/paxarc/bin/python", "-m", "uvicorn", "python.fastapi.app:app", "--host", "0.0.0.0", "--port", "8040", "--no-proxy-headers"]

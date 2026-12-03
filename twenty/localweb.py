import socket

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

LOCAL_HOSTS = ("127.0.0.1", "localhost")
LOCAL_CLIENTS = ("127.0.0.1", "::1", "testclient")
PAGE_POLICY = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
               "img-src 'self' data: blob:; connect-src 'self'; frame-ancestors 'none'")
SAFE = ("GET", "HEAD", "OPTIONS")


def host_name(value: str) -> str:
    value = (value or "").strip().lower()
    if value.startswith("["):
        return value.split("]")[0] + "]"
    return value.split(":")[0]


def origin_host(value: str) -> str:
    value = (value or "").strip().lower()
    if "://" not in value:
        return ""
    return host_name(value.split("://", 1)[1].split("/")[0])


def protect(app: FastAPI):
    @app.middleware("http")
    async def only_this_computer(request: Request, call_next):
        if host_name(request.headers.get("host", "")) not in LOCAL_HOSTS:
            return JSONResponse({"detail": "This page only answers this computer."}, status_code=403)
        if request.method not in SAFE:
            origin = request.headers.get("origin")
            if origin is not None and origin_host(origin) not in LOCAL_HOSTS:
                return JSONResponse({"detail": "Requests from other websites are refused."}, status_code=403)
            if request.headers.get("sec-fetch-site") == "cross-site":
                return JSONResponse({"detail": "Requests from other websites are refused."}, status_code=403)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        html = response.headers.get("content-type", "").startswith("text/html")
        response.headers["Content-Security-Policy"] = PAGE_POLICY if html else "default-src 'self'; frame-ancestors 'none'"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response


def only_local(request: Request):
    client = request.client.host if request.client else ""
    if client not in LOCAL_CLIENTS:
        raise HTTPException(403, "Settings can only be changed on this computer.")
    if request.method not in SAFE:
        origin = request.headers.get("origin")
        if not origin or origin_host(origin) not in LOCAL_HOSTS:
            raise HTTPException(403, "Settings can only be changed from the game page.")


def free_port(preferred: int) -> int:
    for port in (preferred, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            try:
                probe.bind(("127.0.0.1", port))
            except OSError:
                continue
            return probe.getsockname()[1]
    raise RuntimeError("No free port.")


def server(app: FastAPI, port: int) -> uvicorn.Server:
    return uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning", log_config=None))


def run(app: FastAPI, port: int):
    port = free_port(port)
    print(f"Open http://127.0.0.1:{port}  (Ctrl+C to stop)", flush=True)
    server(app, port).run()

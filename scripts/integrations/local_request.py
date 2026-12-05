"""Loopback HTTP boundary for integrations that expose local privileges."""

from fastapi import HTTPException, Request

LOCAL_HOSTS = {"127.0.0.1", "::1", "localhost"}


def local_origin(request: Request, *, json_post: bool = False) -> str:
    expected = f"{request.url.scheme}://{request.url.netloc}"
    origin = request.headers.get("origin")
    if request.url.hostname not in LOCAL_HOSTS or (origin is not None and origin != expected):
        raise HTTPException(403, "Diese Funktion benötigt einen lokalen Studio-Ursprung.")
    if json_post:
        media_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
        if media_type != "application/json":
            raise HTTPException(415, "Diese Aktion benötigt eine JSON-Anfrage.")
    return expected

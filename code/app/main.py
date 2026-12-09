from collections.abc import Awaitable, Callable

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from sqlalchemy.exc import SQLAlchemyError

from app import auth, catalog, customer_orders, staff_orders
from app.config import get_settings
from app.db import check_database

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.2.0",
    description="Сервис заказов «Утиные истории».",
)


@app.get("/", tags=["service"])
def root() -> dict[str, str]:
    return {
        "service": settings.app_name,
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health", tags=["service"])
def health() -> dict[str, str]:
    """Confirm that both the API process and PostgreSQL are reachable."""

    try:
        check_database()
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="database unavailable",
        ) from exc

    return {"status": "ok", "database": "ok"}

@app.middleware("http")
async def preserve_response_media_type(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, error: RequestValidationError) -> JSONResponse:
    details = [
        {"loc": item["loc"], "type": item["type"], "msg": item["msg"]}
        for item in error.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": details})


app.include_router(auth.router)
app.include_router(catalog.router)
app.include_router(customer_orders.router)
app.include_router(staff_orders.router)

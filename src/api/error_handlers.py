from collections.abc import Callable

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from application import AlreadyExistsError, NotFoundError
from domain.ordering import InvalidOrderStateError, OrderItemNotFoundError
from domain.shared import BusinessRuleError, ConcurrentChangeError


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(NotFoundError, _respond_with(status.HTTP_404_NOT_FOUND))
    app.add_exception_handler(
        OrderItemNotFoundError, _respond_with(status.HTTP_404_NOT_FOUND)
    )
    app.add_exception_handler(
        AlreadyExistsError, _respond_with(status.HTTP_409_CONFLICT)
    )
    app.add_exception_handler(
        InvalidOrderStateError, _respond_with(status.HTTP_409_CONFLICT)
    )
    app.add_exception_handler(
        ConcurrentChangeError, _respond_with(status.HTTP_409_CONFLICT)
    )
    app.add_exception_handler(
        BusinessRuleError, _respond_with(status.HTTP_422_UNPROCESSABLE_CONTENT)
    )


def _respond_with(status_code: int) -> Callable[[Request, Exception], JSONResponse]:
    def handle(_: Request, error: Exception) -> JSONResponse:
        return JSONResponse(status_code=status_code, content={"detail": str(error)})

    return handle

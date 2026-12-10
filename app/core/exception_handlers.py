import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.core.error_code import ErrorCode
from app.core.exceptions import AgentExecutionError, NotFoundError, PermissionDeniedError
from app.schemas.error import ErrorResponse

logger = logging.getLogger(__name__)


def _error_response(error_code: ErrorCode) -> JSONResponse:
    body = ErrorResponse(
        code=error_code.code,
        message=error_code.message,
        data=None,
    )
    return JSONResponse(status_code=error_code.code, content=body.model_dump())


async def not_found_handler(_request: Request, exc: NotFoundError):
    logger.warning("NotFoundError: %s", exc)
    return _error_response(ErrorCode.NOT_FOUND)


async def permission_denied_handler(_request: Request, exc: PermissionDeniedError):
    logger.warning("PermissionDeniedError: %s", exc)
    return _error_response(ErrorCode.FORBIDDEN)


async def value_error_handler(_request: Request, exc: ValueError):
    logger.warning("ValueError: %s", exc)
    return _error_response(ErrorCode.BAD_REQUEST)


async def validation_error_handler(_request: Request, exc: RequestValidationError):
    logger.warning("RequestValidationError: %s", exc.errors())
    return _error_response(ErrorCode.BAD_REQUEST)


async def agent_execution_error_handler(_request: Request, exc: AgentExecutionError):
    logger.exception("AgentExecutionError: %s", exc)
    return _error_response(ErrorCode.INTERNAL_ERROR)


async def sqlalchemy_error_handler(_request: Request, exc: SQLAlchemyError):
    logger.exception("SQLAlchemyError: %s", exc)
    return _error_response(ErrorCode.INTERNAL_ERROR)


async def unhandled_exception_handler(_request: Request, exc: Exception):
    logger.exception("Unhandled exception: %s", exc)
    return _error_response(ErrorCode.INTERNAL_ERROR)


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(NotFoundError, not_found_handler)
    app.add_exception_handler(PermissionDeniedError, permission_denied_handler)
    app.add_exception_handler(ValueError, value_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(AgentExecutionError, agent_execution_error_handler)
    app.add_exception_handler(SQLAlchemyError, sqlalchemy_error_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)

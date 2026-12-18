from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError

try:
    from editorial_alerts.core.exceptions import (
        InvalidDomainDataError,
        ModelEvaluationError,
        ResourceNotFoundError,
    )
except ModuleNotFoundError:
    from editorial_alerts.core.exceptions import (
        InvalidDomainDataError,
        ModelEvaluationError,
        ResourceNotFoundError,
    )


async def resource_not_found_handler(
    request: Request,
    exc: ResourceNotFoundError,
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"error": "resource_not_found", "detail": str(exc)},
    )


async def invalid_domain_data_handler(
    request: Request,
    exc: InvalidDomainDataError,
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"error": "invalid_domain_data", "detail": str(exc)},
    )


async def pydantic_validation_error_handler(
    request: Request,
    exc: ValidationError,
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={
            "error": "validation_error",
            "detail": jsonable_encoder(exc.errors()),
        },
    )


async def fastapi_validation_error_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={
            "error": "request_validation_error",
            "detail": jsonable_encoder(exc.errors()),
        },
    )


async def model_evaluation_error_handler(
    request: Request,
    exc: ModelEvaluationError,
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_502_BAD_GATEWAY,
        content={
            "error": "model_evaluation_failed",
            "detail": str(exc),
            "prediction_uuid": str(exc.prediction_uuid),
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ResourceNotFoundError, resource_not_found_handler)
    app.add_exception_handler(InvalidDomainDataError, invalid_domain_data_handler)
    app.add_exception_handler(ValidationError, pydantic_validation_error_handler)
    app.add_exception_handler(
        RequestValidationError,
        fastapi_validation_error_handler,
    )
    app.add_exception_handler(ModelEvaluationError, model_evaluation_error_handler)

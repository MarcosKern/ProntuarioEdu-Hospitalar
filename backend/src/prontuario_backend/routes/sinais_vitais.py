from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from prontuario_backend.controllers import sinais_vitais
from prontuario_backend.routes.atendimentos import autor_local_de_teste
from prontuario_backend.views.errors import API_ERRORS, documented_errors
from prontuario_backend.views.pagination import PageResponse
from prontuario_backend.views.sinais_vitais import (
    SinaisVitaisCreate,
    SinaisVitaisListQuery,
    SinaisVitaisResponse,
)

router = APIRouter(
    tags=["Sinais vitais"],
    responses=API_ERRORS | documented_errors(422),
)

ERROR_EXAMPLES = {
    "404": {
        "content": {
            "application/json": {
                "example": {
                    "error": {
                        "code": "http_404",
                        "request_id": "52fe0d3d-1816-4a6d-b6ab-4018956152d1",
                        "message": "Sinal vital não encontrado",
                    }
                }
            }
        }
    },
    "422": {
        "content": {
            "application/json": {
                "example": {
                    "error": {
                        "code": "validation_error",
                        "request_id": "52fe0d3d-1816-4a6d-b6ab-4018956152d1",
                    }
                }
            }
        }
    },
}


@router.post(
    "/api/v1/atendimentos/{atendimento_id}/sinais-vitais",
    response_model=SinaisVitaisResponse,
    status_code=201,
    summary="Registrar sinais vitais",
    description=(
        "Registra uma aferição de sinais vitais para um atendimento fictício. "
        "A autoria vem da configuração local e não é aceita no corpo."
    ),
    operation_id="criar_sinais_vitais",
    responses=documented_errors(404, 503),
    openapi_extra={"responses": ERROR_EXAMPLES},
)
def criar_sinais_vitais(
    atendimento_id: UUID,
    payload: SinaisVitaisCreate,
    autor_id: Annotated[str, Depends(autor_local_de_teste)],
):
    return sinais_vitais.criar(
        str(atendimento_id),
        payload.model_dump(mode="json"),
        autor_id,
    )


@router.get(
    "/api/v1/atendimentos/{atendimento_id}/sinais-vitais",
    response_model=PageResponse[SinaisVitaisResponse],
    summary="Listar sinais vitais do atendimento",
    description=(
        "Lista aferições do atendimento fictício em ordem de medição decrescente, "
        "com filtro opcional por período e paginação."
    ),
    operation_id="listar_sinais_vitais_por_atendimento",
    responses=documented_errors(404),
    openapi_extra={"responses": ERROR_EXAMPLES},
)
def listar_sinais_vitais(
    atendimento_id: UUID,
    params: Annotated[SinaisVitaisListQuery, Query()],
):
    return sinais_vitais.listar(
        str(atendimento_id),
        params.limit,
        params.offset,
        params.medido_desde,
        params.medido_ate,
    )


@router.get(
    "/api/v1/sinais-vitais/{id}",
    response_model=SinaisVitaisResponse,
    summary="Consultar sinais vitais",
    description="Consulta uma aferição de sinais vitais pelo UUID.",
    operation_id="buscar_sinais_vitais",
    responses=documented_errors(404),
    openapi_extra={"responses": ERROR_EXAMPLES},
)
def buscar_sinais_vitais(id: UUID):
    return sinais_vitais.buscar(str(id))

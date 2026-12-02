from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from prontuario_backend.controllers import leitos
from prontuario_backend.views.errors import ERROR_RESPONSES, ErrorResponse
from prontuario_backend.views.leitos import (
    LeitoCreate,
    LeitoPatch,
    LeitoResponse,
)
from prontuario_backend.views.pagination import PageResponse, PaginationParams

router = APIRouter()
ERRORS = (405, 413, 415, 422, 429, 500, 503)
READ_ERRORS = (405, 413, 422, 429, 500, 503)
NOT_FOUND_ERRORS = (404, *READ_ERRORS)
CREATE_RESPONSES = {
    **{status: ERROR_RESPONSES[status] for status in ERRORS},
    404: ERROR_RESPONSES[404],
    409: {
        "model": ErrorResponse,
        "description": "Código de leito já cadastrado nesta unidade",
    },
}


@router.post(
    "/api/v1/unidades/{unidade_id}/leitos",
    response_model=LeitoResponse,
    status_code=201,
    tags=["Leitos"],
    summary="Cadastrar leito",
    description="Cria um leito na unidade informada. A situação inicial vem do MySQL.",
    operation_id="criar_leito",
    responses=CREATE_RESPONSES,
)
def criar_leito(unidade_id: UUID, payload: LeitoCreate):
    return leitos.criar(str(unidade_id), payload.model_dump())


@router.get(
    "/api/v1/unidades/{unidade_id}/leitos",
    response_model=PageResponse[LeitoResponse],
    tags=["Leitos"],
    summary="Listar leitos da unidade",
    description="Retorna leitos da unidade ordenados por código e ID, em páginas.",
    operation_id="listar_leitos",
    responses={status: ERROR_RESPONSES[status] for status in NOT_FOUND_ERRORS},
)
def listar_leitos(
    unidade_id: UUID,
    params: Annotated[PaginationParams, Query()],
):
    return leitos.listar(str(unidade_id), params.limit, params.offset)


@router.get(
    "/api/v1/leitos/{id}",
    response_model=LeitoResponse,
    tags=["Leitos"],
    summary="Consultar leito",
    description="Consulta um leito pelo UUID.",
    operation_id="buscar_leito",
    responses={status: ERROR_RESPONSES[status] for status in NOT_FOUND_ERRORS},
)
def buscar_leito(id: UUID):
    return leitos.buscar(str(id))


@router.patch(
    "/api/v1/leitos/{id}",
    response_model=LeitoResponse,
    tags=["Leitos"],
    summary="Atualizar leito",
    description="Atualiza parcialmente o código. ID, unidade e situação são preservados.",
    operation_id="atualizar_leito",
    responses={
        **{status: ERROR_RESPONSES[status] for status in ERRORS},
        404: ERROR_RESPONSES[404],
        409: {
            "model": ErrorResponse,
            "description": "Código de leito já cadastrado nesta unidade",
        },
    },
)
def atualizar_leito(id: UUID, payload: LeitoPatch):
    return leitos.atualizar(str(id), payload.model_dump(exclude_unset=True))

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from prontuario_backend.controllers import leitos
from prontuario_backend.views.errors import API_ERRORS, ErrorResponse, documented_errors
from prontuario_backend.views.leitos import (
    LeitoCreate,
    LeitoPatch,
    LeitoResponse,
)
from prontuario_backend.views.pagination import PageResponse, PaginationParams

router = APIRouter(
    prefix="/api/v1",
    tags=["Leitos"],
    responses=API_ERRORS | documented_errors(404, 422),
)
WRITE_RESPONSES = documented_errors(415) | {
    409: {
        "model": ErrorResponse,
        "description": "Código de leito já cadastrado nesta unidade",
    },
}


@router.post(
    "/unidades/{unidade_id}/leitos",
    response_model=LeitoResponse,
    status_code=201,
    summary="Cadastrar leito",
    description="Cria um leito na unidade informada. A situação inicial vem do MySQL.",
    operation_id="criar_leito",
    responses=WRITE_RESPONSES,
)
def criar_leito(unidade_id: UUID, payload: LeitoCreate):
    return leitos.criar(str(unidade_id), payload.model_dump())


@router.get(
    "/unidades/{unidade_id}/leitos",
    response_model=PageResponse[LeitoResponse],
    summary="Listar leitos da unidade",
    description="Retorna leitos da unidade ordenados por código e ID, em páginas.",
    operation_id="listar_leitos",
)
def listar_leitos(
    unidade_id: UUID,
    params: Annotated[PaginationParams, Query()],
):
    return leitos.listar(str(unidade_id), params.limit, params.offset)


@router.get(
    "/leitos/{id}",
    response_model=LeitoResponse,
    summary="Consultar leito",
    description="Consulta um leito pelo UUID.",
    operation_id="buscar_leito",
)
def buscar_leito(id: UUID):
    return leitos.buscar(str(id))


@router.patch(
    "/leitos/{id}",
    response_model=LeitoResponse,
    summary="Atualizar leito",
    description="Atualiza parcialmente o código. ID, unidade e situação são preservados.",
    operation_id="atualizar_leito",
    responses=WRITE_RESPONSES,
)
def atualizar_leito(id: UUID, payload: LeitoPatch):
    return leitos.atualizar(str(id), payload.model_dump(exclude_unset=True))

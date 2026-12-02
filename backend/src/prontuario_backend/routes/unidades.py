from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response

from prontuario_backend.controllers import unidades
from prontuario_backend.views.errors import API_ERRORS, documented_errors
from prontuario_backend.views.pagination import PageResponse, PaginationParams
from prontuario_backend.views.unidades import (
    UnidadeCreate,
    UnidadePatch,
    UnidadeResponse,
)

router = APIRouter(
    prefix="/api/v1/unidades",
    tags=["Unidades"],
    responses=API_ERRORS | documented_errors(422),
)


@router.post(
    "",
    response_model=UnidadeResponse,
    status_code=201,
    summary="Cadastrar unidade",
    description="Cria uma unidade com código único. A unidade começa ativa.",
    operation_id="criar_unidade",
    responses=documented_errors(409),
)
def criar_unidade(payload: UnidadeCreate):
    return unidades.criar(payload.model_dump())


@router.get(
    "",
    response_model=PageResponse[UnidadeResponse],
    summary="Listar unidades ativas",
    description="Retorna unidades ativas ordenadas por nome e ID, em páginas.",
    operation_id="listar_unidades",
)
def listar_unidades(params: Annotated[PaginationParams, Query()]):
    return unidades.listar(params.limit, params.offset)


@router.get(
    "/{id}",
    response_model=UnidadeResponse,
    summary="Consultar unidade",
    description="Consulta uma unidade pelo UUID.",
    operation_id="buscar_unidade",
    responses=documented_errors(404),
)
def buscar_unidade(id: UUID):
    return unidades.buscar(str(id))


@router.patch(
    "/{id}",
    response_model=UnidadeResponse,
    summary="Atualizar unidade",
    description="Atualiza parcialmente o nome e/ou o tipo. Código e ID são preservados.",
    operation_id="atualizar_unidade",
    responses=documented_errors(404),
)
def atualizar_unidade(id: UUID, payload: UnidadePatch):
    return unidades.atualizar(str(id), payload.model_dump(exclude_unset=True))


@router.delete(
    "/{id}",
    status_code=204,
    summary="Desativar unidade",
    description="Desativa a unidade sem excluir o registro do banco.",
    operation_id="desativar_unidade",
    responses=documented_errors(404),
)
def desativar_unidade(id: UUID):
    unidades.desativar(str(id))
    return Response(status_code=204)

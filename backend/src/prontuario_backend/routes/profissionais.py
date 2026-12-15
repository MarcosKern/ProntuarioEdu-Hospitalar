from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response

from prontuario_backend.controllers import profissionais
from prontuario_backend.views.errors import API_ERRORS, documented_errors
from prontuario_backend.views.pagination import PageResponse
from prontuario_backend.views.profissionais import (
    ProfissionalCreate,
    ProfissionalFilters,
    ProfissionalPatch,
    ProfissionalResponse,
)

router = APIRouter(
    prefix="/api/v1/profissionais",
    tags=["Profissionais"],
    responses=API_ERRORS | documented_errors(422),
)


@router.post(
    "",
    response_model=ProfissionalResponse,
    status_code=201,
    summary="Cadastrar profissional",
    description="Adiciona um profissional ao cadastro.",
    operation_id="criar_profissional",
)
def criar_profissional(payload: ProfissionalCreate):
    return profissionais.criar(payload.model_dump())


@router.get(
    "",
    response_model=PageResponse[ProfissionalResponse],
    summary="Listar profissionais ativos",
    description=(
        "Lista profissionais ativos com filtros opcionais por nome e categoria "
        "e paginação; os filtros procuram o texto informado."
    ),
    operation_id="listar_profissionais",
)
def listar_profissionais(params: Annotated[ProfissionalFilters, Query()]):
    return profissionais.listar(
        params.limit,
        params.offset,
        params.nome,
        params.categoria,
    )


@router.get(
    "/{id}",
    response_model=ProfissionalResponse,
    summary="Consultar profissional",
    description="Consulta um profissional pelo UUID.",
    operation_id="buscar_profissional",
    responses=documented_errors(404),
)
def buscar_profissional(id: UUID):
    return profissionais.buscar(str(id))


@router.patch(
    "/{id}",
    response_model=ProfissionalResponse,
    summary="Atualizar profissional",
    description="Atualiza parcialmente os campos permitidos do cadastro.",
    operation_id="atualizar_profissional",
    responses=documented_errors(404),
)
def atualizar_profissional(id: UUID, payload: ProfissionalPatch):
    return profissionais.atualizar(
        str(id),
        payload.model_dump(exclude_unset=True),
    )


@router.delete(
    "/{id}",
    status_code=204,
    summary="Desativar profissional",
    description="Desativa o profissional sem remover o registro do cadastro.",
    operation_id="desativar_profissional",
    responses=documented_errors(404),
)
def desativar_profissional(id: UUID):
    profissionais.desativar(str(id))
    return Response(status_code=204)

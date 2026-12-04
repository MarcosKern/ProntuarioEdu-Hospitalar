from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from prontuario_backend.controllers import turmas
from prontuario_backend.views.errors import API_ERRORS, documented_errors
from prontuario_backend.views.pagination import PageResponse
from prontuario_backend.views.turmas import (
    TurmaCreate,
    TurmaFilters,
    TurmaPatch,
    TurmaResponse,
)

router = APIRouter(
    prefix="/api/v1/turmas",
    tags=["Turmas"],
    responses=API_ERRORS | documented_errors(422),
)


@router.post(
    "",
    response_model=TurmaResponse,
    status_code=201,
    summary="Cadastrar turma",
    description="Cria uma turma para um professor existente. O status inicial é ativa.",
    operation_id="criar_turma",
    responses=documented_errors(404, 409),
)
def criar_turma(payload: TurmaCreate):
    return turmas.criar(payload.model_dump())


@router.get(
    "",
    response_model=PageResponse[TurmaResponse],
    summary="Listar turmas",
    description="Retorna turmas ordenadas por nome e ID, opcionalmente filtradas por professor.",
    operation_id="listar_turmas",
)
def listar_turmas(params: Annotated[TurmaFilters, Query()]):
    return turmas.listar(
        params.limit,
        params.offset,
        params.professor_id,
    )


@router.get(
    "/{id}",
    response_model=TurmaResponse,
    summary="Consultar turma",
    description="Consulta uma turma pelo UUID.",
    operation_id="buscar_turma",
    responses=documented_errors(404),
)
def buscar_turma(id: UUID):
    return turmas.buscar(str(id))


@router.patch(
    "/{id}",
    response_model=TurmaResponse,
    summary="Atualizar turma",
    description="Atualiza parcialmente o nome e/ou período; código e professor são preservados.",
    operation_id="atualizar_turma",
    responses=documented_errors(404),
)
def atualizar_turma(id: UUID, payload: TurmaPatch):
    return turmas.atualizar(str(id), payload.model_dump(exclude_unset=True))


@router.post(
    "/{id}/encerramento",
    response_model=TurmaResponse,
    summary="Encerrar turma",
    description="Marca a turma como encerrada sem remover seus dados.",
    operation_id="encerrar_turma",
    responses=documented_errors(404),
)
def encerrar_turma(id: UUID):
    return turmas.encerrar(str(id))

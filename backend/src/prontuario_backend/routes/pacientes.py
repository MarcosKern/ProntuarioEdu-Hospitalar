from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response

from prontuario_backend.controllers import pacientes
from prontuario_backend.views.errors import API_ERRORS, documented_errors
from prontuario_backend.views.pacientes import (
    PacienteCreate,
    PacientePatch,
    PacienteResponse,
)
from prontuario_backend.views.pagination import PageResponse, PaginationParams

router = APIRouter(
    prefix="/api/v1/pacientes",
    tags=["Pacientes"],
    responses=API_ERRORS | documented_errors(422),
)


@router.post(
    "",
    response_model=PacienteResponse,
    status_code=201,
    summary="Cadastrar paciente",
    description="Cria um paciente com identificador único. O paciente começa ativo.",
    operation_id="criar_paciente",
    responses=documented_errors(409),
)
def criar_paciente(payload: PacienteCreate):
    return pacientes.criar(payload.model_dump())


@router.get(
    "",
    response_model=PageResponse[PacienteResponse],
    summary="Listar pacientes fictícios ativos",
    description="Retorna pacientes fictícios ativos ordenados por nome e ID, em páginas.",
    operation_id="listar_pacientes",
)
def listar_pacientes(params: Annotated[PaginationParams, Query()]):
    return pacientes.listar(params.limit, params.offset)


@router.get(
    "/{id}",
    response_model=PacienteResponse,
    summary="Consultar paciente",
    description="Consulta um paciente pelo UUID.",
    operation_id="buscar_paciente",
    responses=documented_errors(404),
)
def buscar_paciente(id: UUID):
    return pacientes.buscar(str(id))


@router.patch(
    "/{id}",
    response_model=PacienteResponse,
    summary="Atualizar paciente",
    description="Atualiza nome, nascimento ou sexo. Identificador e ID são preservados.",
    operation_id="atualizar_paciente",
    responses=documented_errors(404),
)
def atualizar_paciente(id: UUID, payload: PacientePatch):
    return pacientes.atualizar(str(id), payload.model_dump(exclude_unset=True))


@router.delete(
    "/{id}",
    status_code=204,
    summary="Desativar paciente",
    description="Desativa o paciente sem excluir o registro do banco.",
    operation_id="desativar_paciente",
    responses=documented_errors(404),
)
def desativar_paciente(id: UUID):
    pacientes.desativar(str(id))
    return Response(status_code=204)

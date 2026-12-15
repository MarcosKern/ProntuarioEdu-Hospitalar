from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from prontuario_backend.controllers import agendamentos
from prontuario_backend.views.agendamentos import (
    AgendamentoCreate,
    AgendamentoFilters,
    AgendamentoPatch,
    AgendamentoResponse,
)
from prontuario_backend.views.errors import API_ERRORS, documented_errors
from prontuario_backend.views.pagination import PageResponse

router = APIRouter(
    prefix="/api/v1/agendamentos",
    tags=["Agendamentos"],
    responses=API_ERRORS | documented_errors(422),
)


@router.post(
    "",
    response_model=AgendamentoResponse,
    status_code=201,
    summary="Cadastrar agendamento",
    description="Cria uma consulta fictícia para um paciente fictício ativo e uma unidade ativa.",
    operation_id="criar_agendamento",
    responses=documented_errors(404),
)
def criar_agendamento(payload: AgendamentoCreate):
    return agendamentos.criar(payload.model_dump())


@router.get(
    "",
    response_model=PageResponse[AgendamentoResponse],
    summary="Listar agendamentos",
    description="Retorna agendamentos fictícios ordenados pelo horário inicial e pelo ID.",
    operation_id="listar_agendamentos",
)
def listar_agendamentos(params: Annotated[AgendamentoFilters, Query()]):
    return agendamentos.listar(
        params.limit,
        params.offset,
        params.paciente_id,
        params.unidade_id,
        params.status,
        params.inicio_previsto_de,
        params.inicio_previsto_ate,
        params.fim_previsto_de,
        params.fim_previsto_ate,
    )


@router.get(
    "/{id}",
    response_model=AgendamentoResponse,
    summary="Consultar agendamento",
    description="Consulta um agendamento pelo UUID.",
    operation_id="buscar_agendamento",
    responses=documented_errors(404),
)
def buscar_agendamento(id: UUID):
    return agendamentos.buscar(str(id))


@router.patch(
    "/{id}",
    response_model=AgendamentoResponse,
    summary="Reagendar consulta",
    description="Altera parcialmente inicio_previsto_em e/ou fim_previsto_em.",
    operation_id="reagendar_agendamento",
    responses=documented_errors(404, 409),
)
def reagendar_agendamento(id: UUID, payload: AgendamentoPatch):
    return agendamentos.reagendar(str(id), payload.model_dump(exclude_unset=True))


@router.post(
    "/{id}/cancelamento",
    response_model=AgendamentoResponse,
    summary="Cancelar agendamento",
    description="Marca o agendamento como cancelado sem remover o registro.",
    operation_id="cancelar_agendamento",
    responses=documented_errors(404, 409),
)
def cancelar_agendamento(id: UUID):
    return agendamentos.cancelar(str(id))

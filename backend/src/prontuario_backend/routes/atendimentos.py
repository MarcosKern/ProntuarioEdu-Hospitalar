from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from prontuario_backend.controllers import atendimentos
from prontuario_backend.views.atendimentos import (
    AtendimentoCreate,
    AtendimentoFilters,
    AtendimentoPatch,
    AtendimentoResponse,
)
from prontuario_backend.views.errors import API_ERRORS, documented_errors
from prontuario_backend.views.pagination import PageResponse

router = APIRouter(
    prefix="/api/v1",
    tags=["Atendimentos"],
    responses=API_ERRORS | documented_errors(422),
)


@router.post(
    "/pacientes/{paciente_id}/atendimentos",
    response_model=AtendimentoResponse,
    status_code=201,
    summary="Abrir atendimento",
    description="Cria um atendimento fictício para o paciente usando o autor local de testes.",
    operation_id="criar_atendimento",
    responses=documented_errors(404, 503),
)
def criar_atendimento(paciente_id: UUID, payload: AtendimentoCreate):
    return atendimentos.criar(
        str(paciente_id),
        payload.model_dump(),
    )


@router.get(
    "/pacientes/{paciente_id}/atendimentos",
    response_model=PageResponse[AtendimentoResponse],
    summary="Listar episódios do paciente",
    description="Lista atendimentos paginados do paciente fictício.",
    operation_id="listar_atendimentos_paciente",
    responses=documented_errors(404),
)
def listar_atendimentos_paciente(
    paciente_id: UUID,
    filtros: Annotated[AtendimentoFilters, Query()],
):
    return atendimentos.listar(
        str(paciente_id),
        filtros.limit,
        filtros.offset,
        filtros.tipo_atendimento,
        filtros.status,
    )


@router.get(
    "/atendimentos/{atendimento_id}",
    response_model=AtendimentoResponse,
    summary="Consultar atendimento",
    description="Consulta um atendimento pelo UUID.",
    operation_id="buscar_atendimento",
    responses=documented_errors(404),
)
def buscar_atendimento(atendimento_id: UUID):
    return atendimentos.buscar(str(atendimento_id))


@router.patch(
    "/atendimentos/{atendimento_id}",
    response_model=AtendimentoResponse,
    summary="Corrigir resumo do atendimento",
    description="Atualiza apenas diagnostico_resumo; null limpa o resumo.",
    operation_id="atualizar_resumo_atendimento",
    responses=documented_errors(404),
)
def atualizar_resumo_atendimento(
    atendimento_id: UUID,
    payload: AtendimentoPatch,
):
    return atendimentos.atualizar(
        str(atendimento_id),
        payload.model_dump(exclude_unset=True),
    )

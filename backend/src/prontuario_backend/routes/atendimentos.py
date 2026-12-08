from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from prontuario_backend.config.settings import get_settings
from prontuario_backend.controllers import atendimentos
from prontuario_backend.models import users
from prontuario_backend.views.atendimentos import (
    AtendimentoCreate,
    AtendimentoListQuery,
    AtendimentoPatch,
    AtendimentoResponse,
)
from prontuario_backend.views.errors import API_ERRORS, documented_errors
from prontuario_backend.views.pagination import PageResponse

router = APIRouter(
    tags=["Atendimentos"],
    responses=API_ERRORS | documented_errors(422),
)


def autor_local_de_teste():
    settings = get_settings()
    author_id = settings.atendimento_test_author_id
    if settings.app_env not in {"development", "test"} or not author_id:
        raise HTTPException(503, "Identidade local de autoria não configurada")

    try:
        author_id = str(UUID(author_id))
    except ValueError:
        raise HTTPException(
            503, "Identidade local de autoria não configurada"
        ) from None

    author = users.buscar_cadastro_por_id(author_id)
    if author is None or author["ativo"] != 1:
        raise HTTPException(503, "Identidade local de autoria não configurada")
    return author_id


@router.post(
    "/api/v1/pacientes/{paciente_id}/atendimentos",
    response_model=AtendimentoResponse,
    status_code=201,
    summary="Abrir atendimento fictício",
    description=(
        "Cria um episódio para um paciente fictício. A autoria vem da configuração "
        "local e não é aceita no corpo da requisição."
    ),
    operation_id="criar_atendimento",
    responses=documented_errors(404),
)
def criar_atendimento(
    paciente_id: UUID,
    payload: AtendimentoCreate,
    autor_id: Annotated[str, Depends(autor_local_de_teste)],
):
    return atendimentos.criar(
        str(paciente_id), payload.model_dump(mode="json"), autor_id
    )


@router.get(
    "/api/v1/pacientes/{paciente_id}/atendimentos",
    response_model=PageResponse[AtendimentoResponse],
    summary="Listar atendimentos do paciente",
    description=(
        "Lista episódios fictícios do paciente, ordenados por admissão decrescente, "
        "com filtros opcionais e paginação."
    ),
    operation_id="listar_atendimentos_por_paciente",
    responses=documented_errors(404),
)
def listar_atendimentos(
    paciente_id: UUID,
    params: Annotated[AtendimentoListQuery, Query()],
):
    return atendimentos.listar(
        str(paciente_id),
        params.limit,
        params.offset,
        params.tipo_atendimento,
        params.status,
    )


@router.get(
    "/api/v1/atendimentos/{id}",
    response_model=AtendimentoResponse,
    summary="Consultar atendimento",
    description="Consulta um atendimento associado a um paciente fictício pelo UUID.",
    operation_id="buscar_atendimento",
    responses=documented_errors(404),
)
def buscar_atendimento(id: UUID):
    return atendimentos.buscar(str(id))


@router.patch(
    "/api/v1/atendimentos/{id}",
    response_model=AtendimentoResponse,
    summary="Corrigir resumo do atendimento",
    description="Atualiza somente diagnostico_resumo; null limpa o resumo.",
    operation_id="atualizar_resumo_atendimento",
    responses=documented_errors(404),
)
def atualizar_resumo_atendimento(id: UUID, payload: AtendimentoPatch):
    return atendimentos.atualizar_resumo(
        str(id), payload.model_dump(exclude_unset=True)
    )

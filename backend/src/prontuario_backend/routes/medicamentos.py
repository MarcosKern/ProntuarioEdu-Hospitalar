from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response

from prontuario_backend.controllers import medicamentos
from prontuario_backend.views.errors import API_ERRORS, documented_errors
from prontuario_backend.views.medicamentos import (
    MedicamentoCreate,
    MedicamentoListQuery,
    MedicamentoPatch,
    MedicamentoResponse,
)
from prontuario_backend.views.pagination import PageResponse

router = APIRouter(
    prefix="/api/v1/medicamentos",
    tags=["Medicamentos"],
    responses=API_ERRORS | documented_errors(422),
)


@router.post(
    "",
    response_model=MedicamentoResponse,
    status_code=201,
    summary="Cadastrar medicamento",
    description="Adiciona um medicamento ao catálogo.",
    operation_id="criar_medicamento",
)
def criar_medicamento(payload: MedicamentoCreate):
    return medicamentos.criar(payload.model_dump())


@router.get(
    "",
    response_model=PageResponse[MedicamentoResponse],
    summary="Listar medicamentos ativos",
    description=(
        "Lista o catálogo ativo por nome, com paginação e filtro opcional literal."
    ),
    operation_id="listar_medicamentos",
)
def listar_medicamentos(params: Annotated[MedicamentoListQuery, Query()]):
    return medicamentos.listar(params.limit, params.offset, params.nome)


@router.get(
    "/{id}",
    response_model=MedicamentoResponse,
    summary="Consultar medicamento",
    description="Consulta um medicamento pelo UUID.",
    operation_id="buscar_medicamento",
    responses=documented_errors(404),
)
def buscar_medicamento(id: UUID):
    return medicamentos.buscar(str(id))


@router.patch(
    "/{id}",
    response_model=MedicamentoResponse,
    summary="Atualizar medicamento",
    description="Atualiza parcialmente os campos permitidos do catálogo.",
    operation_id="atualizar_medicamento",
    responses=documented_errors(404),
)
def atualizar_medicamento(id: UUID, payload: MedicamentoPatch):
    return medicamentos.atualizar(str(id), payload.model_dump(exclude_unset=True))


@router.delete(
    "/{id}",
    status_code=204,
    summary="Desativar medicamento",
    description="Desativa o medicamento sem remover o registro do catálogo.",
    operation_id="desativar_medicamento",
    responses=documented_errors(404),
)
def desativar_medicamento(id: UUID):
    medicamentos.desativar(str(id))
    return Response(status_code=204)

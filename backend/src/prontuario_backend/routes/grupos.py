from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response

from prontuario_backend.controllers import grupos
from prontuario_backend.routes.atendimentos import autor_local_de_teste
from prontuario_backend.views.errors import API_ERRORS, documented_errors
from prontuario_backend.views.grupos import (
    GrupoMembroCreate,
    GrupoMembroResponse,
    GrupoNome,
    GrupoResponse,
)
from prontuario_backend.views.pagination import PageResponse, PaginationParams

router = APIRouter(
    prefix="/api/v1",
    tags=["Grupos de trabalho"],
    responses=API_ERRORS | documented_errors(422),
)


@router.post(
    "/turmas/{turma_id}/grupos",
    response_model=GrupoResponse,
    status_code=201,
    summary="Cadastrar grupo",
    description="Cadastra um grupo na turma com a identidade local de autoria.",
    operation_id="criar_grupo",
    responses=documented_errors(404, 503),
)
def criar_grupo(
    turma_id: UUID,
    payload: GrupoNome,
    autor: Annotated[str, Depends(autor_local_de_teste)],
):
    return grupos.criar(str(turma_id), payload.nome, autor)


@router.get(
    "/turmas/{turma_id}/grupos",
    response_model=PageResponse[GrupoResponse],
    status_code=200,
    summary="Listar grupos da turma",
    description="Lista os grupos em ordem de nome e ID.",
    operation_id="listar_grupos",
    responses=documented_errors(404),
)
def listar_grupos(turma_id: UUID, params: Annotated[PaginationParams, Query()]):
    return grupos.listar(str(turma_id), params)


@router.get(
    "/grupos/{id}",
    response_model=GrupoResponse,
    status_code=200,
    summary="Consultar grupo",
    description="Consulta um grupo pelo UUID.",
    operation_id="buscar_grupo",
    responses=documented_errors(404),
)
def buscar_grupo(id: UUID):
    return grupos.buscar(str(id))


@router.patch(
    "/grupos/{id}",
    response_model=GrupoResponse,
    status_code=200,
    summary="Editar grupo",
    description="Altera o nome do grupo preservando a turma e a autoria.",
    operation_id="atualizar_grupo",
    responses=documented_errors(404),
)
def atualizar_grupo(id: UUID, payload: GrupoNome):
    return grupos.atualizar(str(id), payload.nome)


@router.post(
    "/grupos/{id}/encerramento",
    response_model=GrupoResponse,
    status_code=200,
    summary="Encerrar grupo",
    description="Encerra o grupo preservando seu histórico.",
    operation_id="encerrar_grupo",
    responses=documented_errors(404),
)
def encerrar_grupo(id: UUID):
    return grupos.encerrar(str(id))


@router.get(
    "/grupos/{grupo_id}/membros",
    response_model=PageResponse[GrupoMembroResponse],
    status_code=200,
    summary="Listar membros ativos",
    description="Lista os vínculos ativos de alunos com matrícula ativa.",
    operation_id="listar_membros_grupo",
    responses=documented_errors(404),
)
def listar_membros_grupo(grupo_id: UUID, params: Annotated[PaginationParams, Query()]):
    return grupos.listar_membros(str(grupo_id), params)


@router.post(
    "/grupos/{grupo_id}/membros",
    response_model=GrupoMembroResponse,
    status_code=201,
    summary="Vincular aluno ao grupo",
    description="Vincula um aluno com matrícula ativa na turma do grupo.",
    operation_id="adicionar_membro_grupo",
    responses=documented_errors(404, 409),
)
def adicionar_membro_grupo(grupo_id: UUID, payload: GrupoMembroCreate):
    return grupos.adicionar_membro(str(grupo_id), str(payload.aluno_id))


@router.delete(
    "/grupos/{grupo_id}/membros/{membro_id}",
    response_model=None,
    status_code=204,
    summary="Encerrar vínculo de membro",
    description="Encerra o vínculo pelo UUID no grupo informado.",
    operation_id="encerrar_membro_grupo",
    responses=documented_errors(404, 409),
)
def encerrar_membro_grupo(grupo_id: UUID, membro_id: UUID):
    grupos.encerrar_membro(str(grupo_id), str(membro_id))
    return Response(status_code=204)

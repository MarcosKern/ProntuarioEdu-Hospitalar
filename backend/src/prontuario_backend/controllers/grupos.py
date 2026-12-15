from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from prontuario_backend.models import grupo_membros, grupos, turmas


def _turma(turma_id):
    if turmas.buscar_por_id(turma_id) is None:
        raise HTTPException(404, "Turma não encontrada")


def _grupo(registro):
    if registro is None:
        raise HTTPException(404, "Grupo não encontrado")
    return registro


def _pagina(items, total, params):
    return {
        "items": items,
        "total": total,
        "limit": params.limit,
        "offset": params.offset,
    }


def criar(turma_id, nome, autor):
    _turma(turma_id)
    try:
        return grupos.criar({"turma_id": turma_id, "nome": nome, "criado_por": autor})
    except IntegrityError as exc:
        if getattr(exc.orig, "args", (None,))[0] == 1452:
            raise HTTPException(404, "Turma ou autor não encontrado") from None
        raise


def listar(turma_id, params):
    _turma(turma_id)
    itens, total = grupos.listar_por_turma(turma_id, params.limit, params.offset)
    return _pagina(itens, total, params)


def buscar(grupo_id):
    return _grupo(grupos.buscar_por_id(grupo_id))


def atualizar(grupo_id, nome):
    return _grupo(grupos.atualizar_nome(grupo_id, nome))


def encerrar(grupo_id):
    return _grupo(grupos.encerrar(grupo_id))


def listar_membros(grupo_id, params):
    buscar(grupo_id)
    itens, total = grupo_membros.listar_ativos_paginados(
        grupo_id, params.limit, params.offset
    )
    return _pagina(itens, total, params)


def adicionar_membro(grupo_id, aluno_id):
    buscar(grupo_id)
    try:
        return grupo_membros.adicionar(grupo_id, aluno_id)
    except ValueError:
        buscar(grupo_id)
        raise HTTPException(
            409, "Aluno sem matrícula ativa, grupo encerrado ou vínculo duplicado"
        ) from None


def encerrar_membro(grupo_id, membro_id):
    buscar(grupo_id)
    try:
        membro = grupo_membros.encerrar(grupo_id, membro_id)
    except ValueError:
        raise HTTPException(409, "Matrícula do membro incompatível") from None
    if membro is None:
        raise HTTPException(404, "Membro não encontrado no grupo")

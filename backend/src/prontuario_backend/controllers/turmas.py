from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from prontuario_backend.models import turmas


def criar(dados):
    dados["professor_id"] = str(dados["professor_id"])
    if not turmas.professor_existe(dados["professor_id"]):
        raise HTTPException(404, "Professor não encontrado")
    try:
        return turmas.criar(dados)
    except IntegrityError as exc:
        if _duplicidade_de_codigo(exc):
            raise HTTPException(409, "Código de turma já cadastrado") from None
        if _professor_nao_encontrado(exc):
            raise HTTPException(404, "Professor não encontrado") from None
        raise


def listar(limite, deslocamento, professor_id=None):
    items, total = turmas.listar_paginadas(
        limite,
        deslocamento,
        str(professor_id) if professor_id is not None else None,
    )
    return {
        "items": items,
        "total": total,
        "limit": limite,
        "offset": deslocamento,
    }


def buscar(turma_id):
    turma = turmas.buscar_por_id(turma_id)
    if turma is None:
        raise HTTPException(404, "Turma não encontrada")
    return turma


def atualizar(turma_id, dados):
    turma = turmas.atualizar(turma_id, dados)
    if turma is None:
        raise HTTPException(404, "Turma não encontrada")
    return turma


def encerrar(turma_id):
    turma = turmas.encerrar(turma_id)
    if turma is None:
        raise HTTPException(404, "Turma não encontrada")
    return turma


def _duplicidade_de_codigo(exc):
    args = getattr(exc.orig, "args", ())
    if len(args) < 2 or args[0] != 1062 or not isinstance(args[1], str):
        return False
    key = args[1].rsplit(" for key ", 1)[-1].strip("'`")
    return key in {"codigo", "cadastro__turmas.codigo"}


def _professor_nao_encontrado(exc):
    args = getattr(exc.orig, "args", ())
    return (
        len(args) >= 2
        and args[0] == 1452
        and isinstance(args[1], str)
        and "fk_cadastro_turmas_351f751be6" in args[1]
    )

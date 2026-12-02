from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from prontuario_backend.models import leitos, unidades


def criar(unidade_id, dados):
    if unidades.buscar_por_id(unidade_id) is None:
        raise HTTPException(404, "Unidade não encontrada")
    try:
        return leitos.criar(unidade_id, dados["codigo"])
    except IntegrityError as exc:
        if _duplicidade_codigo(exc):
            raise HTTPException(
                409, "Código de leito já cadastrado nesta unidade"
            ) from None
        raise


def listar(unidade_id, limite, deslocamento):
    if unidades.buscar_por_id(unidade_id) is None:
        raise HTTPException(404, "Unidade não encontrada")
    items, total = leitos.listar_por_unidade_paginada(unidade_id, limite, deslocamento)
    return {
        "items": items,
        "total": total,
        "limit": limite,
        "offset": deslocamento,
    }


def buscar(leito_id):
    leito = leitos.buscar_por_id(leito_id)
    if leito is None:
        raise HTTPException(404, "Leito não encontrado")
    return leito


def atualizar(leito_id, dados):
    try:
        leito = leitos.atualizar_codigo(leito_id, dados["codigo"])
        if leito is None:
            raise HTTPException(404, "Leito não encontrado")
        return leito
    except IntegrityError as exc:
        if _duplicidade_codigo(exc):
            raise HTTPException(
                409, "Código de leito já cadastrado nesta unidade"
            ) from None
        raise


def _duplicidade_codigo(exc):
    args = getattr(exc.orig, "args", ())
    if len(args) < 2 or args[0] != 1062 or not isinstance(args[1], str):
        return False
    key = args[1].rsplit(" for key ", 1)[-1].strip("'`")
    return (
        key
        in {
            "unidade_id",
            "cadastro__leitos.unidade_id",
            "cadastro__leitos.UNIQUE",
            "cadastro__leitos",
        }
        or "unidade_id" in key
        and "codigo" in key
    )

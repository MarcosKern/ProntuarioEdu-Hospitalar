from fastapi import HTTPException

from prontuario_backend.models import profissionais


def criar(dados):
    return profissionais.criar(dados)


def listar(limite, deslocamento, nome=None, categoria=None):
    items, total = profissionais.listar_ativos_paginados(
        limite,
        deslocamento,
        nome,
        categoria,
    )

    return {
        "items": items,
        "total": total,
        "limit": limite,
        "offset": deslocamento,
    }


def buscar(profissional_id):
    profissional = profissionais.buscar_por_id(profissional_id)

    if profissional is None:
        raise HTTPException(
            status_code=404,
            detail="Profissional não encontrado",
        )

    return profissional


def atualizar(profissional_id, dados):
    profissional = profissionais.atualizar(profissional_id, dados)

    if profissional is None:
        raise HTTPException(
            status_code=404,
            detail="Profissional não encontrado",
        )

    return profissional


def desativar(profissional_id):
    profissional = profissionais.desativar(profissional_id)

    if profissional is None:
        raise HTTPException(
            status_code=404,
            detail="Profissional não encontrado",
        )

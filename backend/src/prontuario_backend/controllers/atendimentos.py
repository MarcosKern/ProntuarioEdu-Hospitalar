from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from prontuario_backend.models import atendimentos


def criar(paciente_id, dados):
    if atendimentos.buscar_paciente_ficticio(paciente_id) is None:
        raise HTTPException(404, "Paciente não encontrado")
    dados["unidade_id"] = str(dados["unidade_id"])
    if atendimentos.buscar_unidade_ativa(dados["unidade_id"]) is None:
        raise HTTPException(404, "Unidade não encontrada")

    try:
        atendimento = atendimentos.criar(paciente_id, dados)
    except IntegrityError:
        raise HTTPException(404, "Paciente ou unidade não encontrado") from None
    if atendimento is None:
        raise HTTPException(
            503,
            "Identidade local de atendimento não configurada",
        )
    return atendimento


def listar(paciente_id, limite, deslocamento, tipo_atendimento=None, status=None):
    if atendimentos.buscar_paciente_ficticio(paciente_id) is None:
        raise HTTPException(404, "Paciente não encontrado")
    items, total = atendimentos.listar(
        paciente_id,
        limite,
        deslocamento,
        tipo_atendimento,
        status,
    )
    return {
        "items": items,
        "total": total,
        "limit": limite,
        "offset": deslocamento,
    }


def buscar(atendimento_id):
    atendimento = atendimentos.buscar_por_id(atendimento_id)
    if atendimento is None:
        raise HTTPException(404, "Atendimento não encontrado")
    return atendimento


def atualizar(atendimento_id, dados):
    atendimento = atendimentos.atualizar(atendimento_id, dados)
    if atendimento is None:
        raise HTTPException(404, "Atendimento não encontrado")
    return atendimento

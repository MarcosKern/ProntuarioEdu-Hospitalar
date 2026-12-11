from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from prontuario_backend.models import atendimentos, sinais_vitais


def criar(atendimento_id, dados, autor_id):
    if atendimentos.buscar_por_id(atendimento_id) is None:
        raise HTTPException(404, "Atendimento não encontrado")
    try:
        return sinais_vitais.registrar(
            dados
            | {
                "atendimento_id": atendimento_id,
                "registrado_por_usuario_id": autor_id,
            }
        )
    except ValueError:
        raise HTTPException(422, "Dados de sinais vitais inválidos") from None
    except IntegrityError:
        raise HTTPException(404, "Atendimento ou autor não encontrado") from None


def listar(
    atendimento_id,
    limite,
    deslocamento,
    medido_desde,
    medido_ate,
):
    if atendimentos.buscar_por_id(atendimento_id) is None:
        raise HTTPException(404, "Atendimento não encontrado")
    items, total = sinais_vitais.listar_por_atendimento_paginada(
        atendimento_id,
        limite,
        deslocamento,
        medido_desde,
        medido_ate,
    )
    return {
        "items": items,
        "total": total,
        "limit": limite,
        "offset": deslocamento,
    }


def buscar(sinal_vital_id):
    sinal_vital = sinais_vitais.buscar_por_id(sinal_vital_id)
    if sinal_vital is None:
        raise HTTPException(404, "Sinal vital não encontrado")
    return sinal_vital

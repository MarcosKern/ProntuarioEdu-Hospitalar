from fastapi import HTTPException

from prontuario_backend.models import agendamentos


def criar(dados):
    paciente_id = str(dados["paciente_id"])
    unidade_id = str(dados["unidade_id"])
    if not agendamentos.paciente_existe(paciente_id):
        raise HTTPException(404, "Paciente fictício não encontrado")
    if not agendamentos.unidade_existe(unidade_id):
        raise HTTPException(404, "Unidade não encontrada")

    dados["paciente_id"] = paciente_id
    dados["unidade_id"] = unidade_id
    return agendamentos.criar(dados)


def listar(
    limite,
    deslocamento,
    paciente_id=None,
    unidade_id=None,
    status=None,
    inicio_previsto_de=None,
    inicio_previsto_ate=None,
    fim_previsto_de=None,
    fim_previsto_ate=None,
):
    items, total = agendamentos.listar_paginados(
        limite,
        deslocamento,
        str(paciente_id) if paciente_id is not None else None,
        str(unidade_id) if unidade_id is not None else None,
        status,
        inicio_previsto_de,
        inicio_previsto_ate,
        fim_previsto_de,
        fim_previsto_ate,
    )
    return {"items": items, "total": total, "limit": limite, "offset": deslocamento}


def buscar(agendamento_id):
    agendamento = agendamentos.buscar_por_id(agendamento_id)
    if agendamento is None:
        raise HTTPException(404, "Agendamento não encontrado")
    return agendamento


def reagendar(agendamento_id, dados):
    try:
        agendamento = agendamentos.reagendar(agendamento_id, dados)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    if agendamento is None:
        raise HTTPException(404, "Agendamento não encontrado")
    return agendamento


def cancelar(agendamento_id):
    agendamento = agendamentos.cancelar(agendamento_id)
    if agendamento is None:
        raise HTTPException(404, "Agendamento não encontrado")
    return agendamento

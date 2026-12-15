from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from prontuario_backend.models import agendamentos, pacientes, unidades


def criar(dados):
    paciente_id = str(dados["paciente_id"])
    unidade_id = str(dados["unidade_id"])
    paciente = pacientes.buscar_por_id(paciente_id)
    if paciente is None or not paciente["ativo"]:
        raise HTTPException(404, "Paciente fictício ativo não encontrado")
    unidade = unidades.buscar_por_id(unidade_id)
    if unidade is None or not unidade["ativo"]:
        raise HTTPException(404, "Unidade ativa não encontrada")
    try:
        return agendamentos.criar(
            dados | {"paciente_id": paciente_id, "unidade_id": unidade_id}
        )
    except IntegrityError as exc:
        if getattr(exc.orig, "args", (None,))[0] == 1452:
            raise HTTPException(404, "Paciente ou unidade não encontrado") from None
        raise
    except ValueError:
        raise HTTPException(422, "Dados de agendamento inválidos") from None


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
    items, total = agendamentos.listar(
        paciente_id=str(paciente_id) if paciente_id else None,
        unidade_id=str(unidade_id) if unidade_id else None,
        status=status,
        de=inicio_previsto_de,
        ate=inicio_previsto_ate,
        fim_de=fim_previsto_de,
        fim_ate=fim_previsto_ate,
        limite=limite,
        deslocamento=deslocamento,
    )
    return {"items": items, "total": total, "limit": limite, "offset": deslocamento}


def buscar(agendamento_id):
    agendamento = agendamentos.buscar_por_id(agendamento_id)
    if agendamento is None:
        raise HTTPException(404, "Agendamento não encontrado")
    return agendamento


def _verificar_transicao(agendamento_id):
    if buscar(agendamento_id)["status"] != agendamentos.STATUS_AGENDADO:
        raise HTTPException(409, "Agendamento não está aberto")


def reagendar(agendamento_id, dados):
    _verificar_transicao(agendamento_id)
    try:
        agendamento = agendamentos.reagendar_parcial(agendamento_id, dados)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    if agendamento is None:
        _verificar_transicao(agendamento_id)
        raise HTTPException(404, "Agendamento não encontrado")
    return agendamento


def cancelar(agendamento_id):
    _verificar_transicao(agendamento_id)
    agendamento = agendamentos.cancelar(agendamento_id)
    if agendamento is None:
        _verificar_transicao(agendamento_id)
        raise HTTPException(404, "Agendamento não encontrado")
    return agendamento

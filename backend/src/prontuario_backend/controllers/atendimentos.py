from fastapi import HTTPException

from prontuario_backend.models import atendimentos, pacientes, unidades


def criar(paciente_id, dados, autor_id):
    if pacientes.buscar_por_id(paciente_id) is None:
        raise HTTPException(404, "Paciente não encontrado")
    if unidades.buscar_por_id(str(dados["unidade_id"])) is None:
        raise HTTPException(404, "Unidade não encontrada")

    return atendimentos.criar(
        dados
        | {
            "paciente_id": paciente_id,
            "criado_por_usuario_id": autor_id,
        }
    )


def listar(paciente_id, limite, deslocamento, tipo_atendimento, status):
    if pacientes.buscar_por_id(paciente_id) is None:
        raise HTTPException(404, "Paciente não encontrado")
    items, total = atendimentos.listar_por_paciente_paginada(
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


def atualizar_resumo(atendimento_id, dados):
    atendimento = atendimentos.atualizar_resumo(
        atendimento_id, dados["diagnostico_resumo"]
    )
    if atendimento is None:
        raise HTTPException(404, "Atendimento não encontrado")
    return atendimento

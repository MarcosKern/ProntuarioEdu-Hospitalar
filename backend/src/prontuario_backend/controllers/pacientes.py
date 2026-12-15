from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from prontuario_backend.models import pacientes


def criar(dados):
    try:
        return pacientes.criar(dados)
    except IntegrityError as exc:
        if _duplicidade_de_identificador(exc):
            raise HTTPException(
                409, "Identificador de paciente já cadastrado"
            ) from None
        raise


def listar(limite, deslocamento):
    items, total = pacientes.listar_ativos_paginados(limite, deslocamento)
    return {
        "items": items,
        "total": total,
        "limit": limite,
        "offset": deslocamento,
    }


def buscar(paciente_id):
    paciente = pacientes.buscar_por_id(paciente_id)
    if paciente is None:
        raise HTTPException(404, "Paciente não encontrado")
    return paciente


def atualizar(paciente_id, dados):
    paciente = pacientes.atualizar(paciente_id, dados)
    if paciente is None:
        raise HTTPException(404, "Paciente não encontrado")
    return paciente


def desativar(paciente_id):
    if not pacientes.desativar(paciente_id):
        raise HTTPException(404, "Paciente não encontrado")


def _duplicidade_de_identificador(exc):
    args = getattr(exc.orig, "args", ())
    if len(args) < 2 or args[0] != 1062 or not isinstance(args[1], str):
        return False
    key = args[1].rsplit(" for key ", 1)[-1].strip("'`")
    return key in {"identificador", "cadastro__pacientes.identificador"}

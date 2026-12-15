from datetime import UTC, date, datetime
from uuid import uuid4

from sqlalchemy import text

from prontuario_backend.config.database import engine

SELECT_ATENDIMENTO = """
SELECT id, paciente_id, turma_id, unidade_id, contexto_atual_id,
       atendimento_origem_id, tipo_atendimento, diagnostico_resumo,
       admissao_em, alta_em, status, criado_por_usuario_id, criado_em
FROM cadastro__atendimentos
"""


def _buscar_por_id(connection, atendimento_id, paciente_id=None):
    parametros = {"id": atendimento_id}
    filtro = """
WHERE a.id = :id
  AND p.ficticio = 1
"""
    if paciente_id is not None:
        filtro += "  AND a.paciente_id = :paciente_id"
        parametros["paciente_id"] = paciente_id

    row = (
        connection.execute(
            text(
                """
SELECT a.id, a.paciente_id, a.turma_id, a.unidade_id,
       a.contexto_atual_id, a.atendimento_origem_id,
       a.tipo_atendimento, a.diagnostico_resumo,
       a.admissao_em, a.alta_em, a.status,
       a.criado_por_usuario_id, a.criado_em
FROM cadastro__atendimentos a
JOIN cadastro__pacientes p ON p.id = a.paciente_id
"""
                + filtro
            ),
            parametros,
        )
        .mappings()
        .one_or_none()
    )
    return dict(row) if row else None


def buscar_por_id(atendimento_id, paciente_id=None):
    if not isinstance(atendimento_id, str) or not atendimento_id:
        return None
    if paciente_id is not None and (
        not isinstance(paciente_id, str) or not paciente_id
    ):
        return None

    with engine().connect() as connection:
        return _buscar_por_id(connection, atendimento_id, paciente_id)


def _normalizar_admissao(valor):
    if isinstance(valor, datetime):
        admissao = valor
    elif isinstance(valor, date):
        admissao = datetime.combine(valor, datetime.min.time())
    elif isinstance(valor, str):
        texto = valor.strip()
        if not texto:
            raise ValueError("Admissão deve ser uma data/hora válida")
        try:
            admissao = datetime.fromisoformat(texto.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError("Admissão deve estar no formato ISO.") from None
    else:
        raise ValueError("Admissão deve estar no formato ISO.")

    if admissao.tzinfo is not None:
        admissao = admissao.astimezone(UTC).replace(tzinfo=None)
    else:
        admissao = admissao.replace(tzinfo=None)
    return admissao


def criar(dados):
    if not isinstance(dados, dict):
        raise ValueError("Dados do atendimento são obrigatórios")

    paciente_id = dados.get("paciente_id")
    unidade_id = dados.get("unidade_id")
    autor_id = dados.get("criado_por_usuario_id")
    tipo_atendimento = dados.get("tipo_atendimento")

    for campo, valor in (
        ("paciente_id", paciente_id),
        ("unidade_id", unidade_id),
        ("tipo_atendimento", tipo_atendimento),
        ("criado_por_usuario_id", autor_id),
    ):
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError(f"{campo} é obrigatório")

    admissao = _normalizar_admissao(dados.get("admissao_em"))
    atendimento_id = str(uuid4())

    with engine().begin() as connection:
        paciente = (
            connection.execute(
                text("SELECT ficticio FROM cadastro__pacientes WHERE id = :id"),
                {"id": paciente_id},
            )
            .mappings()
            .one_or_none()
        )
        if paciente is None:
            raise ValueError("Paciente não encontrado")
        if paciente["ficticio"] != 1:
            raise ValueError("Somente pacientes fictícios podem receber atendimentos")

        connection.execute(
            text(
                """
                INSERT INTO cadastro__atendimentos (
                    id, paciente_id, turma_id, unidade_id,
                    tipo_atendimento, diagnostico_resumo, admissao_em,
                    criado_por_usuario_id
                )
                VALUES (
                    :id, :paciente_id, :turma_id, :unidade_id,
                    :tipo_atendimento, :diagnostico_resumo, :admissao_em,
                    :criado_por_usuario_id
                )
                """
            ),
            {
                "id": atendimento_id,
                "paciente_id": paciente_id,
                "turma_id": dados.get("turma_id"),
                "unidade_id": unidade_id,
                "tipo_atendimento": tipo_atendimento,
                "diagnostico_resumo": dados.get("diagnostico_resumo"),
                "admissao_em": admissao,
                "criado_por_usuario_id": autor_id,
            },
        )
        return _buscar_por_id(connection, atendimento_id, paciente_id)


def atualizar_resumo(atendimento_id, resumo):
    if not isinstance(atendimento_id, str) or not atendimento_id:
        return None
    if resumo is not None and not isinstance(resumo, str):
        raise ValueError("Resumo deve ser texto ou null")

    with engine().begin() as connection:
        resultado = connection.execute(
            text(
                """
                UPDATE cadastro__atendimentos a
                JOIN cadastro__pacientes p
                  ON p.id = a.paciente_id AND p.ficticio = 1
                SET a.diagnostico_resumo = :resumo
                WHERE a.id = :id
                """
            ),
            {"id": atendimento_id, "resumo": resumo},
        )
        if resultado.rowcount == 0:
            return None
        return _buscar_por_id(connection, atendimento_id)


def listar_por_paciente(
    paciente_id,
    limite,
    deslocamento=0,
    tipo_atendimento=None,
    status=None,
):
    if not isinstance(paciente_id, str) or not paciente_id:
        return []
    _validar_paginacao(limite, deslocamento)
    where, filtros = _filtros_listagem(tipo_atendimento, status)
    parametros = filtros | {
        "paciente_id": paciente_id,
        "limite": limite,
        "deslocamento": deslocamento,
    }

    with engine().connect() as connection:
        rows = (
            connection.execute(
                text(
                    """
SELECT a.id, a.paciente_id, a.unidade_id, a.tipo_atendimento,
       a.admissao_em, a.status, a.diagnostico_resumo
FROM cadastro__atendimentos a
JOIN cadastro__pacientes p ON p.id = a.paciente_id
WHERE a.paciente_id = :paciente_id
  AND p.ficticio = 1
"""
                    + where
                    + """
ORDER BY a.admissao_em DESC, a.id
LIMIT :limite OFFSET :deslocamento
"""
                ),
                parametros,
            )
            .mappings()
            .all()
        )
    return [dict(row) for row in rows]


def listar_por_paciente_paginada(
    paciente_id,
    limite,
    deslocamento=0,
    tipo_atendimento=None,
    status=None,
):
    if not isinstance(paciente_id, str) or not paciente_id:
        return [], 0
    _validar_paginacao(limite, deslocamento)
    where, filtros = _filtros_listagem(tipo_atendimento, status)
    parametros = filtros | {
        "paciente_id": paciente_id,
        "limite": limite,
        "deslocamento": deslocamento,
    }

    with engine().connect() as connection, connection.begin():
        total = connection.execute(
            text(
                """
SELECT COUNT(*)
FROM cadastro__atendimentos a
JOIN cadastro__pacientes p ON p.id = a.paciente_id
WHERE a.paciente_id = :paciente_id
  AND p.ficticio = 1
"""
                + where
            ),
            filtros | {"paciente_id": paciente_id},
        ).scalar_one()
        rows = (
            connection.execute(
                text(
                    """
SELECT a.id, a.paciente_id, a.unidade_id, a.tipo_atendimento,
       a.admissao_em, a.status, a.diagnostico_resumo
FROM cadastro__atendimentos a
JOIN cadastro__pacientes p ON p.id = a.paciente_id
WHERE a.paciente_id = :paciente_id
  AND p.ficticio = 1
"""
                    + where
                    + """
ORDER BY a.admissao_em DESC, a.id
LIMIT :limite OFFSET :deslocamento
"""
                ),
                parametros,
            )
            .mappings()
            .all()
        )
    return [dict(row) for row in rows], total


def listar_por_paciente_paginados(
    paciente_id,
    limite,
    deslocamento=0,
    tipo_atendimento=None,
    status=None,
):
    return listar_por_paciente_paginada(
        paciente_id,
        limite,
        deslocamento,
        tipo_atendimento,
        status,
    )


def _filtros_listagem(tipo_atendimento, status):
    clauses = []
    parametros = {}
    if tipo_atendimento is not None:
        if not isinstance(tipo_atendimento, str) or not tipo_atendimento.strip():
            raise ValueError("Tipo de atendimento inválido")
        clauses.append("  AND a.tipo_atendimento = :tipo_atendimento")
        parametros["tipo_atendimento"] = tipo_atendimento
    if status is not None:
        if not isinstance(status, str) or not status.strip():
            raise ValueError("Status do atendimento inválido")
        clauses.append("  AND a.status = :status")
        parametros["status"] = status
    return "".join(clause + "\n" for clause in clauses), parametros


def _validar_paginacao(limite, deslocamento):
    if (
        isinstance(limite, bool)
        or not isinstance(limite, int)
        or not 1 <= limite <= 100
    ):
        raise ValueError("Limite da listagem deve ser um inteiro entre 1 e 100")
    if (
        isinstance(deslocamento, bool)
        or not isinstance(deslocamento, int)
        or not 0 <= deslocamento <= 100000
    ):
        raise ValueError(
            "Deslocamento da listagem deve ser um inteiro entre 0 e 100000"
        )

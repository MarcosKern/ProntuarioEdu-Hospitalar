from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import text

from prontuario_backend.config.database import engine

SELECT_ATENDIMENTO = """
SELECT id, paciente_id, unidade_id, tipo_atendimento, diagnostico_resumo,
       admissao_em, status, criado_por_usuario_id, criado_em
FROM cadastro__atendimentos
"""


def _utc_naive(value: datetime) -> datetime:
    return value.astimezone(UTC).replace(tzinfo=None)


def _como_utc(value):
    if not isinstance(value, datetime):
        return value
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def buscar_paciente_ficticio(paciente_id):
    if not isinstance(paciente_id, str) or not paciente_id:
        return None
    with engine().connect() as connection:
        row = (
            connection.execute(
                text(
                    """
                SELECT id
                FROM cadastro__pacientes
                WHERE id = :id AND ficticio = 1 AND ativo = 1
                """
                ),
                {"id": paciente_id},
            )
            .mappings()
            .one_or_none()
        )
        return dict(row) if row else None


def buscar_unidade_ativa(unidade_id):
    if not isinstance(unidade_id, str) or not unidade_id:
        return None
    with engine().connect() as connection:
        row = (
            connection.execute(
                text(
                    """
                SELECT id
                FROM cadastro__unidades
                WHERE id = :id AND ativo = 1
                """
                ),
                {"id": unidade_id},
            )
            .mappings()
            .one_or_none()
        )
        return dict(row) if row else None


def buscar_autor_teste():
    with engine().connect() as connection:
        row = (
            connection.execute(
                text(
                    """
                SELECT id
                FROM cadastro__usuarios
                WHERE login = 'atendimento-teste' AND ativo = 1
                """
                )
            )
            .mappings()
            .one_or_none()
        )
        return dict(row) if row else None


def _buscar_por_id(connection, atendimento_id, paciente_id=None):
    parameters = {"id": atendimento_id}
    filtro_paciente = ""
    if paciente_id is not None:
        filtro_paciente = " AND paciente_id = :paciente_id"
        parameters["paciente_id"] = paciente_id
    row = (
        connection.execute(
            text(
                SELECT_ATENDIMENTO
                + """
                WHERE id = :id
                  AND EXISTS (
                      SELECT 1
                      FROM cadastro__pacientes
                      WHERE cadastro__pacientes.id = cadastro__atendimentos.paciente_id
                        AND cadastro__pacientes.ficticio = 1
                        AND cadastro__pacientes.ativo = 1
                  )
                """
                + filtro_paciente
            ),
            parameters,
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        return None
    result = dict(row)
    result["admissao_em"] = _como_utc(result.get("admissao_em"))
    return result


def criar(paciente_id, dados):
    atendimento_id = str(uuid4())
    autor = buscar_autor_teste()
    if autor is None:
        return None

    with engine().begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO cadastro__atendimentos (
                    id, paciente_id, unidade_id, tipo_atendimento,
                    diagnostico_resumo, admissao_em, status,
                    criado_por_usuario_id
                )
                VALUES (
                    :id, :paciente_id, :unidade_id, :tipo_atendimento,
                    NULL, :admissao_em, 'ativo', :autor_id
                )
                """
            ),
            {
                "id": atendimento_id,
                "paciente_id": paciente_id,
                "unidade_id": dados["unidade_id"],
                "tipo_atendimento": dados["tipo_atendimento"],
                "admissao_em": _utc_naive(dados["admissao_em"]),
                "autor_id": autor["id"],
            },
        )
        return _buscar_por_id(connection, atendimento_id)


def listar(paciente_id, limite, deslocamento, tipo_atendimento=None, status=None):
    conditions = ["paciente_id = :paciente_id"]
    parameters = {"paciente_id": paciente_id}
    if tipo_atendimento:
        conditions.append("tipo_atendimento = :tipo_atendimento")
        parameters["tipo_atendimento"] = tipo_atendimento
    if status:
        conditions.append("status = :status")
        parameters["status"] = status
    where = " WHERE " + " AND ".join(conditions)

    with engine().connect() as connection:
        total = connection.execute(
            text("SELECT COUNT(*) FROM cadastro__atendimentos" + where),
            parameters,
        ).scalar_one()
        parameters.update({"limite": limite, "deslocamento": deslocamento})
        rows = (
            connection.execute(
                text(
                    SELECT_ATENDIMENTO
                    + where
                    + " ORDER BY admissao_em DESC, id LIMIT :limite OFFSET :deslocamento"
                ),
                parameters,
            )
            .mappings()
            .all()
        )
    items = []
    for row in rows:
        item = dict(row)
        item["admissao_em"] = _como_utc(item.get("admissao_em"))
        items.append(item)
    return items, total


def buscar_por_id(atendimento_id):
    with engine().connect() as connection:
        return _buscar_por_id(connection, atendimento_id)


def atualizar(atendimento_id, dados):
    if not dados or set(dados) != {"diagnostico_resumo"}:
        raise ValueError("Atualização deve conter apenas diagnostico_resumo")
    with engine().begin() as connection:
        if _buscar_por_id(connection, atendimento_id) is None:
            return None
        connection.execute(
            text(
                """
                UPDATE cadastro__atendimentos
                SET diagnostico_resumo = :diagnostico_resumo
                WHERE id = :id
                  AND EXISTS (
                      SELECT 1
                      FROM cadastro__pacientes
                      WHERE cadastro__pacientes.id = cadastro__atendimentos.paciente_id
                        AND cadastro__pacientes.ficticio = 1
                        AND cadastro__pacientes.ativo = 1
                  )
                """
            ),
            {
                "id": atendimento_id,
                "diagnostico_resumo": dados["diagnostico_resumo"],
            },
        )
        return _buscar_por_id(connection, atendimento_id)

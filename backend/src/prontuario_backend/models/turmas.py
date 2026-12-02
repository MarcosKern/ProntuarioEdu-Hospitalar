from sqlalchemy import text

from prontuario_backend.config.database import engine


SELECT_TURMA = """
SELECT id, codigo, nome, professor_id, periodo, status, criado_em
FROM cadastro__turmas
"""


def buscar_por_id(turma_id):
    if not isinstance(turma_id, str) or not turma_id:
        return None

    with engine().connect() as connection:
        row = (
            connection.execute(
                text(SELECT_TURMA + " WHERE id = :id"),
                {"id": turma_id},
            )
            .mappings()
            .one_or_none()
        )

    return dict(row) if row else None


def buscar_por_codigo(codigo):
    if not isinstance(codigo, str) or not codigo:
        return None

    with engine().connect() as connection:
        row = (
            connection.execute(
                text(SELECT_TURMA + " WHERE codigo = :codigo"),
                {"codigo": codigo},
            )
            .mappings()
            .one_or_none()
        )

    return dict(row) if row else None


def listar(professor_id, limite, deslocamento=0):
    if not isinstance(professor_id, str) or not professor_id:
        return []

    if (
        isinstance(limite, bool)
        or not isinstance(limite, int)
        or limite < 0
    ):
        raise ValueError("Limite da listagem deve ser um inteiro não negativo")
    if (
        isinstance(deslocamento, bool)
        or not isinstance(deslocamento, int)
        or deslocamento < 0
    ):
        raise ValueError("Deslocamento da listagem deve ser um inteiro não negativo")

    with engine().connect() as connection:
        rows = (
            connection.execute(
                text(
                    SELECT_TURMA
                    + """
                    WHERE professor_id = :professor_id
                    ORDER BY nome, id
                    LIMIT :limite OFFSET :deslocamento
                    """
                ),
                {
                    "professor_id": professor_id,
                    "limite": limite,
                    "deslocamento": deslocamento,
                },
            )
            .mappings()
            .all()
        )

    return [dict(row) for row in rows]

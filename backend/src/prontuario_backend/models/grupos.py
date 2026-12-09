from sqlalchemy import text

from prontuario_backend.config.database import engine

SELECT_GRUPO = """
SELECT id, turma_id, nome, criado_por, status, criado_em
FROM cadastro__grupos_trabalho
"""


def buscar_por_id(grupo_id):
    if not isinstance(grupo_id, str) or not grupo_id:
        return None

    with engine().connect() as connection:
        row = (
            connection.execute(
                text(SELECT_GRUPO + " WHERE id = :id"),
                {"id": grupo_id},
            )
            .mappings()
            .one_or_none()
        )
    return dict(row) if row else None


def listar_por_turma(turma_id, limite, deslocamento=0):
    if not isinstance(turma_id, str) or not turma_id:
        return [], 0
    _validar_paginacao(limite, deslocamento)

    parametros = {
        "turma_id": turma_id,
        "limite": limite,
        "deslocamento": deslocamento,
    }
    with engine().connect() as connection, connection.begin():
        total = connection.execute(
            text(
                "SELECT COUNT(*) FROM cadastro__grupos_trabalho "
                "WHERE turma_id = :turma_id"
            ),
            {"turma_id": turma_id},
        ).scalar_one()
        rows = (
            connection.execute(
                text(
                    SELECT_GRUPO
                    + """
                    WHERE turma_id = :turma_id
                    ORDER BY nome, id
                    LIMIT :limite OFFSET :deslocamento
                    """
                ),
                parametros,
            )
            .mappings()
            .all()
        )
    return [dict(row) for row in rows], total


def _validar_paginacao(limite, deslocamento):
    if (
        isinstance(limite, bool)
        or not isinstance(limite, int)
        or not 1 <= limite <= 100
    ):
        raise ValueError("Limite de paginação inválido")
    if (
        isinstance(deslocamento, bool)
        or not isinstance(deslocamento, int)
        or not 0 <= deslocamento <= 100000
    ):
        raise ValueError("Deslocamento de paginação inválido")

from uuid import uuid4

from sqlalchemy import text

from prontuario_backend.config.database import engine

STATUS_ENCERRADO = "encerrado"

SELECT_GRUPO = """
SELECT id, turma_id, nome, criado_por, status, criado_em
FROM cadastro__grupos_trabalho
"""


def _buscar_por_id(connection, grupo_id):
    row = (
        connection.execute(
            text(SELECT_GRUPO + " WHERE id = :id"),
            {"id": grupo_id},
        )
        .mappings()
        .one_or_none()
    )
    return dict(row) if row else None


def buscar_por_id(grupo_id):
    if not isinstance(grupo_id, str) or not grupo_id:
        return None

    with engine().connect() as connection:
        return _buscar_por_id(connection, grupo_id)


def criar(dados):
    grupo_id = str(uuid4())
    with engine().begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO cadastro__grupos_trabalho
                    (id, turma_id, nome, criado_por)
                VALUES
                    (:id, :turma_id, :nome, :criado_por)
                """
            ),
            {
                "id": grupo_id,
                "turma_id": dados["turma_id"],
                "nome": dados["nome"],
                "criado_por": dados["criado_por"],
            },
        )
        return _buscar_por_id(connection, grupo_id)


def atualizar_nome(grupo_id, nome):
    if not isinstance(grupo_id, str) or not grupo_id:
        return None

    with engine().begin() as connection:
        if _buscar_por_id(connection, grupo_id) is None:
            return None
        connection.execute(
            text(
                """
                UPDATE cadastro__grupos_trabalho
                SET nome = :nome
                WHERE id = :id
                """
            ),
            {"id": grupo_id, "nome": nome},
        )
        return _buscar_por_id(connection, grupo_id)


def encerrar(grupo_id):
    if not isinstance(grupo_id, str) or not grupo_id:
        return None

    with engine().begin() as connection:
        if _buscar_por_id(connection, grupo_id) is None:
            return None
        connection.execute(
            text(
                """
                UPDATE cadastro__grupos_trabalho
                SET status = :status
                WHERE id = :id
                """
            ),
            {"id": grupo_id, "status": STATUS_ENCERRADO},
        )
        return _buscar_por_id(connection, grupo_id)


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

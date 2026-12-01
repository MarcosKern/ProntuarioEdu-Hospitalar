"""Consultas ao cadastro de leitos no MySQL."""

from uuid import uuid4

from sqlalchemy import text

from prontuario_backend.config.database import engine

SELECT_LEITO = """
SELECT id, unidade_id, codigo, situacao, criado_em
FROM cadastro__leitos
"""


def _buscar_por_id(connection, leito_id):
    row = (
        connection.execute(
            text(SELECT_LEITO + " WHERE id = :id"),
            {"id": leito_id},
        )
        .mappings()
        .one_or_none()
    )
    return dict(row) if row else None


def buscar_por_id(leito_id):
    if not isinstance(leito_id, str) or not leito_id:
        return None
    with engine().connect() as connection:
        return _buscar_por_id(connection, leito_id)


def criar(unidade_id, codigo):
    leito_id = str(uuid4())
    with engine().begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO cadastro__leitos (id, unidade_id, codigo)
                VALUES (:id, :unidade_id, :codigo)
                """
            ),
            {
                "id": leito_id,
                "unidade_id": unidade_id,
                "codigo": codigo,
            },
        )
        return _buscar_por_id(connection, leito_id)


def atualizar_codigo(leito_id, codigo):
    if not isinstance(leito_id, str) or not leito_id:
        return None
    with engine().begin() as connection:
        if _buscar_por_id(connection, leito_id) is None:
            return None
        connection.execute(
            text(
                """
                UPDATE cadastro__leitos
                SET codigo = :codigo
                WHERE id = :id
                """
            ),
            {"id": leito_id, "codigo": codigo},
        )
        return _buscar_por_id(connection, leito_id)

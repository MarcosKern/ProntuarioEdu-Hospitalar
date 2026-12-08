from uuid import uuid4

from sqlalchemy import text

from prontuario_backend.config.database import engine

SELECT_PROFISSIONAL = """
SELECT id, nome, categoria, conselho, numero_registro, uf_registro, ativo, criado_em
FROM cadastro__profissionais
"""


def _buscar_por_id(connection, profissional_id):
    row = (
        connection.execute(
            text(SELECT_PROFISSIONAL + " WHERE id = :id"),
            {"id": profissional_id},
        )
        .mappings()
        .one_or_none()
    )
    return dict(row) if row else None


def buscar_por_id(profissional_id):
    if not isinstance(profissional_id, str) or not profissional_id:
        return None
    with engine().connect() as connection:
        return _buscar_por_id(connection, profissional_id)


def listar_ativos(limite, deslocamento=0):
    _validar_paginacao(limite, deslocamento)

    with engine().connect() as connection:
        rows = (
            connection.execute(
                text(
                    SELECT_PROFISSIONAL
                    + """
                WHERE ativo = 1
                ORDER BY nome, id
                LIMIT :limite OFFSET :deslocamento
                """
                ),
                {"limite": limite, "deslocamento": deslocamento},
            )
            .mappings()
            .all()
        )
    return [dict(row) for row in rows]


def listar_ativos_paginados(limite, deslocamento=0, nome=None, categoria=None):
    _validar_paginacao(limite, deslocamento)
    filtros = ["ativo = 1"]
    parametros = {"limite": limite, "deslocamento": deslocamento}
    if nome is not None:
        filtros.append("nome = :nome")
        parametros["nome"] = nome
    if categoria is not None:
        filtros.append("categoria = :categoria")
        parametros["categoria"] = categoria
    where = " AND ".join(filtros)

    with engine().connect() as connection, connection.begin():
        total = connection.execute(
            text("SELECT COUNT(*) FROM cadastro__profissionais WHERE " + where),
            parametros,
        ).scalar_one()
        rows = (
            connection.execute(
                text(
                    SELECT_PROFISSIONAL
                    + " WHERE "
                    + where
                    + " ORDER BY nome, id "
                    + "LIMIT :limite OFFSET :deslocamento"
                ),
                parametros,
            )
            .mappings()
            .all()
        )
    return [dict(row) for row in rows], total


def criar(dados):
    profissional_id = str(uuid4())
    with engine().begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO cadastro__profissionais
                    (id, nome, categoria, conselho, numero_registro, uf_registro)
                VALUES
                    (:id, :nome, :categoria, :conselho, :numero_registro, :uf_registro)
                """
            ),
            {
                "id": profissional_id,
                "nome": dados["nome"],
                "categoria": dados["categoria"],
                "conselho": dados.get("conselho"),
                "numero_registro": dados.get("numero_registro"),
                "uf_registro": dados.get("uf_registro"),
            },
        )
        return _buscar_por_id(connection, profissional_id)


def atualizar(profissional_id, dados):
    if not isinstance(profissional_id, str) or not profissional_id:
        return None
    campos = {"nome", "categoria", "conselho", "numero_registro", "uf_registro"}
    if not dados or not set(dados).issubset(campos):
        raise ValueError("Atualização deve conter nome, categoria ou dados de registro")

    with engine().begin() as connection:
        if _buscar_por_id(connection, profissional_id) is None:
            return None
        assignments = ", ".join(f"{field} = :{field}" for field in dados)
        parameters = dict(dados)
        parameters["id"] = profissional_id
        connection.execute(
            text(f"UPDATE cadastro__profissionais SET {assignments} WHERE id = :id"),
            parameters,
        )
        return _buscar_por_id(connection, profissional_id)


def desativar(profissional_id):
    if not isinstance(profissional_id, str) or not profissional_id:
        return None
    with engine().begin() as connection:
        if _buscar_por_id(connection, profissional_id) is None:
            return None
        connection.execute(
            text(
                """
                UPDATE cadastro__profissionais
                SET ativo = 0
                WHERE id = :id
                """
            ),
            {"id": profissional_id},
        )
        return _buscar_por_id(connection, profissional_id)


def _validar_paginacao(limite, deslocamento):
    if isinstance(limite, bool) or not isinstance(limite, int) or limite < 0:
        raise ValueError("Limite da listagem deve ser um inteiro não negativo")
    if (
        isinstance(deslocamento, bool)
        or not isinstance(deslocamento, int)
        or deslocamento < 0
    ):
        raise ValueError("Deslocamento da listagem deve ser um inteiro não negativo")

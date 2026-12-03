"""Consultas ao cadastro de profissionais no MySQL."""

from uuid import uuid4

from sqlalchemy import text

from prontuario_backend.config.database import engine

DEFAULT_LIMIT = 20
MAX_LIMIT = 100
MAX_OFFSET = 100000


SELECT_PROFISSIONAL = """
SELECT id, nome, categoria, conselho, numero_registro, uf_registro, ativo, criado_em
FROM cadastro__profissionais
"""


def buscar_por_id(profissional_id):
    if not isinstance(profissional_id, str) or not profissional_id:
        return None

    with engine().connect() as connection:
        row = (
            connection.execute(
                text(SELECT_PROFISSIONAL + " WHERE id = :id"),
                {"id": profissional_id},
            )
            .mappings()
            .one_or_none()
        )
    return dict(row) if row else None


def listar_ativos(limite=DEFAULT_LIMIT, deslocamento=0):
    return listar_ativos_paginados(limite, deslocamento)[0]


def listar_ativos_paginados(
    limite=DEFAULT_LIMIT, deslocamento=0, nome=None, categoria=None
):
    _validar_paginacao(limite, deslocamento)
    where, parametros = _filtros(nome, categoria)
    parametros.update({"limite": limite, "deslocamento": deslocamento})

    with engine().connect() as connection, connection.begin():
        total = connection.execute(
            text(
                "SELECT COUNT(*) FROM cadastro__profissionais WHERE ativo = 1" + where
            ),
            {
                key: value
                for key, value in parametros.items()
                if key not in {"limite", "deslocamento"}
            },
        ).scalar_one()
        rows = (
            connection.execute(
                text(
                    SELECT_PROFISSIONAL
                    + """
                WHERE ativo = 1
                """
                    + where
                    + """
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


def criar(dados):
    profissional_id = str(uuid4())
    with engine().begin() as connection:
        connection.execute(
            text("""
                INSERT INTO cadastro__profissionais
                    (id, nome, categoria, conselho, numero_registro, uf_registro)
                VALUES
                    (:id, :nome, :categoria, :conselho, :numero_registro, :uf_registro)
            """),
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
    campos = {
        "nome",
        "categoria",
        "conselho",
        "numero_registro",
        "uf_registro",
    }
    if not dados or not set(dados).issubset(campos):
        raise ValueError("Atualização contém campos inválidos")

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
            text("""
                UPDATE cadastro__profissionais
                SET ativo = 0
                WHERE id = :id
            """),
            {"id": profissional_id},
        )
        return _buscar_por_id(connection, profissional_id)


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


def _filtros(nome, categoria):
    partes = []
    parametros = {}
    if nome is not None:
        partes.append(" AND nome LIKE :nome ESCAPE '!'")
        parametros["nome"] = f"%{_literal_busca(nome)}%"
    if categoria is not None:
        partes.append(" AND categoria LIKE :categoria ESCAPE '!'")
        parametros["categoria"] = f"%{_literal_busca(categoria)}%"
    return "".join(partes), parametros


def _literal_busca(valor):
    return str(valor).replace("!", "!!").replace("%", "!%").replace("_", "!_")


def _validar_paginacao(limite, deslocamento):
    if isinstance(limite, bool) or not isinstance(limite, int):
        raise TypeError("Limite da listagem deve ser um inteiro")
    if isinstance(deslocamento, bool) or not isinstance(deslocamento, int):
        raise TypeError("Deslocamento da listagem deve ser um inteiro")
    if limite <= 0 or limite > MAX_LIMIT:
        raise ValueError("Limite da listagem deve estar entre 1 e 100")
    if deslocamento < 0 or deslocamento > MAX_OFFSET:
        raise ValueError("Deslocamento da listagem deve estar entre 0 e 100000")

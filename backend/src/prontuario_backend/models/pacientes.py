from datetime import date
from uuid import uuid4

from sqlalchemy import text

from prontuario_backend.config.database import engine

DEFAULT_LIMIT = 20
MAX_LIMIT = 100
MAX_OFFSET = 100000


SELECT_PACIENTES_FICTICIOS = """
SELECT id, identificador, nome, nascimento, sexo, ativo, ficticio, criado_em
FROM cadastro__pacientes
WHERE ficticio = 1
"""


def _buscar_por_id(connection, paciente_id):
    return (
        connection.execute(
            text(SELECT_PACIENTES_FICTICIOS + " AND id = :id"),
            {"id": paciente_id},
        )
        .mappings()
        .one_or_none()
    )


def buscar_por_id(id):
    with engine().connect() as connection:
        return _buscar_por_id(connection, id)


def buscar_por_identificador(identificador):
    with engine().connect() as connection:
        return (
            connection.execute(
                text(
                    SELECT_PACIENTES_FICTICIOS + " AND identificador = :identificador"
                ),
                {"identificador": identificador},
            )
            .mappings()
            .one_or_none()
        )


def buscar_por_nome(nome):
    if not isinstance(nome, str) or not nome.strip():
        raise ValueError("Nome para busca inválido")

    with engine().connect() as connection:
        return (
            connection.execute(
                text(
                    SELECT_PACIENTES_FICTICIOS
                    + " AND nome LIKE :nome ORDER BY nome, id"
                ),
                {"nome": f"%{nome.strip()}%"},
            )
            .mappings()
            .all()
        )


def listar_ativos(limite=DEFAULT_LIMIT, deslocamento=0):
    itens, _ = listar_ativos_paginados(limite, deslocamento)
    return itens


def listar_ativos_paginados(limite=DEFAULT_LIMIT, deslocamento=0):
    if (
        isinstance(limite, bool)
        or not isinstance(limite, int)
        or limite <= 0
        or limite > MAX_LIMIT
    ):
        raise ValueError("Limite de paginação inválido")

    if (
        isinstance(deslocamento, bool)
        or not isinstance(deslocamento, int)
        or deslocamento < 0
        or deslocamento > MAX_OFFSET
    ):
        raise ValueError("Deslocamento de paginação inválido")

    consulta = SELECT_PACIENTES_FICTICIOS + " AND ativo = 1"
    with engine().connect() as connection:
        total = connection.execute(
            text(f"SELECT COUNT(*) FROM ({consulta}) AS ativos")
        ).scalar_one()
        itens = (
            connection.execute(
                text(
                    consulta + " ORDER BY nome, id LIMIT :limite OFFSET :deslocamento"
                ),
                {"limite": limite, "deslocamento": deslocamento},
            )
            .mappings()
            .all()
        )
        return itens, total


def _normalizar_nascimento(valor):
    """
    Converte uma data ISO para datetime.date.
    Aceita None quando o nascimento não foi informado.
    """
    if valor is None or valor == "":
        return None

    if isinstance(valor, date):
        return valor

    try:
        return date.fromisoformat(valor)
    except (TypeError, ValueError):
        raise ValueError("Nascimento deve estar no formato YYYY-MM-DD.") from None


def criar(dados):
    """
    Cria um paciente fictício e retorna os dados cadastrados.
    """

    paciente_id = str(uuid4())

    parametros = {
        "id": paciente_id,
        "identificador": dados["identificador"],
        "nome": dados["nome"],
        "nascimento": _normalizar_nascimento(dados.get("nascimento")),
        "sexo": dados.get("sexo") or None,
    }

    with engine().begin() as sql:
        sql.execute(
            text("""
                INSERT INTO cadastro__pacientes (
                    id,
                    identificador,
                    nome,
                    nascimento,
                    sexo,
                    ficticio
                )
                VALUES (
                    :id,
                    :identificador,
                    :nome,
                    :nascimento,
                    :sexo,
                    1
                )
            """),
            parametros,
        )

        paciente = _buscar_por_id(sql, paciente_id)
        return dict(paciente) if paciente else None


def atualizar(id, dados):
    """
    Atualiza nome, nascimento e sexo de um paciente fictício.
    O identificador e o ID são preservados.
    """

    alteracoes = {}
    if "nome" in dados:
        alteracoes["nome"] = dados["nome"]
    if "nascimento" in dados:
        alteracoes["nascimento"] = _normalizar_nascimento(dados["nascimento"])
    if "sexo" in dados:
        alteracoes["sexo"] = dados["sexo"] or None

    with engine().begin() as sql:
        if alteracoes:
            campos = ", ".join(f"{campo} = :{campo}" for campo in alteracoes)
            sql.execute(
                text(
                    f"UPDATE cadastro__pacientes SET {campos} WHERE id = :id AND ficticio = 1"
                ),
                {"id": id, **alteracoes},
            )
        paciente = _buscar_por_id(sql, id)
        return dict(paciente) if paciente else None


def desativar(id):
    """
    Desativa logicamente um paciente fictício.
    Não remove o registro do banco.
    """

    with engine().begin() as sql:
        resultado = sql.execute(
            text("""
                UPDATE cadastro__pacientes
                SET ativo = 0
                WHERE id = :id
                  AND ficticio = 1
            """),
            {"id": id},
        )

        return resultado.rowcount > 0

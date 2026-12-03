from uuid import uuid4

from sqlalchemy import text

from prontuario_backend.config.database import engine

STATUS_ENCERRADA = "encerrada"


SELECT_TURMAS = """
SELECT
    id,
    codigo,
    nome,
    professor_id,
    periodo,
    status,
    criado_em
FROM cadastro__turmas
"""


def _buscar_por_id(connection, turma_id):
    """
    Busca uma turma pelo ID utilizando a conexão recebida.
    """

    return (
        connection.execute(
            text(SELECT_TURMAS + " WHERE id = :id"),
            {"id": turma_id},
        )
        .mappings()
        .one_or_none()
    )


def buscar_por_id(id):
    """
    Busca uma turma pelo seu identificador.
    Retorna None caso não exista.
    """

    with engine().connect() as connection:
        return _buscar_por_id(connection, id)


def listar():
    """
    Lista todas as turmas cadastradas.
    """

    with engine().connect() as connection:
        return (
            connection.execute(text(SELECT_TURMAS + " ORDER BY nome, id"))
            .mappings()
            .all()
        )


def criar(dados):
    """
    Cria uma turma e retorna os dados cadastrados.

    Valida a existência do professor antes do INSERT.
    O código duplicado é impedido pela restrição UNIQUE do MySQL.
    """

    turma_id = str(uuid4())

    parametros = {
        "id": turma_id,
        "codigo": dados["codigo"],
        "nome": dados["nome"],
        "professor_id": dados["professor_id"],
        "periodo": dados.get("periodo") or None,
    }

    with engine().begin() as sql:
        professor = sql.execute(
            text("""
                SELECT id
                FROM cadastro__usuarios
                WHERE id = :professor_id
            """),
            {"professor_id": parametros["professor_id"]},
        ).first()

        if professor is None:
            raise ValueError("Professor não encontrado.")

        sql.execute(
            text("""
                INSERT INTO cadastro__turmas (
                    id,
                    codigo,
                    nome,
                    professor_id,
                    periodo
                )
                VALUES (
                    :id,
                    :codigo,
                    :nome,
                    :professor_id,
                    :periodo
                )
            """),
            parametros,
        )

        turma = _buscar_por_id(sql, turma_id)

        return dict(turma) if turma else None


def atualizar(id, dados):
    """
    Atualiza o nome e o período de uma turma.

    O código e o professor são preservados.
    Retorna None caso a turma não exista.
    """

    parametros = {
        "id": id,
        "nome": dados["nome"],
        "periodo": dados.get("periodo") or None,
    }

    with engine().begin() as sql:
        resultado = sql.execute(
            text("""
                UPDATE cadastro__turmas
                SET
                    nome = :nome,
                    periodo = :periodo
                WHERE id = :id
            """),
            parametros,
        )

        if resultado.rowcount == 0:
            return None

        turma = _buscar_por_id(sql, id)

        return dict(turma) if turma else None


def encerrar(id):
    """
    Encerra uma turma sem excluir seu registro.

    Preserva o histórico e os relacionamentos existentes.
    Retorna True se a turma foi encerrada.
    Retorna False caso o ID não exista ou não tenha sido alterado.
    """

    with engine().begin() as sql:
        resultado = sql.execute(
            text("""
                UPDATE cadastro__turmas
                SET status = :status
                WHERE id = :id
            """),
            {
                "id": id,
                "status": STATUS_ENCERRADA,
            },
        )

        return resultado.rowcount > 0

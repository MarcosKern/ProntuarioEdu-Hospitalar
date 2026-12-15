from uuid import uuid4

from sqlalchemy import text

from prontuario_backend.config.database import engine

STATUS_ENCERRADA = "encerrada"

SELECT_TURMA = """
SELECT id, codigo, nome, professor_id, periodo, status, criado_em
FROM cadastro__turmas
"""


def _buscar_por_id(connection, turma_id):
    row = (
        connection.execute(
            text(SELECT_TURMA + " WHERE id = :id"),
            {"id": turma_id},
        )
        .mappings()
        .one_or_none()
    )
    return dict(row) if row else None


def professor_existe(professor_id):
    if not isinstance(professor_id, str) or not professor_id:
        return False
    with engine().connect() as connection:
        return (
            connection.execute(
                text("SELECT 1 FROM cadastro__usuarios WHERE id = :id"),
                {"id": professor_id},
            ).scalar_one_or_none()
            is not None
        )


def criar(dados):
    turma_id = str(uuid4())
    with engine().begin() as connection:
        professor = connection.execute(
            text("SELECT 1 FROM cadastro__usuarios WHERE id = :id"),
            {"id": dados["professor_id"]},
        ).scalar_one_or_none()
        if professor is None:
            raise ValueError("Professor não encontrado.")

        connection.execute(
            text(
                """
                INSERT INTO cadastro__turmas
                    (id, codigo, nome, professor_id, periodo)
                VALUES
                    (:id, :codigo, :nome, :professor_id, :periodo)
                """
            ),
            {
                "id": turma_id,
                "codigo": dados["codigo"],
                "nome": dados["nome"],
                "professor_id": dados["professor_id"],
                "periodo": dados.get("periodo") or None,
            },
        )
        return _buscar_por_id(connection, turma_id)


def listar_paginadas(limite, deslocamento, professor_id=None):
    _validar_paginacao(limite, deslocamento)
    where = ""
    parameters = {}
    if professor_id is not None:
        where = " WHERE professor_id = :professor_id"
        parameters["professor_id"] = professor_id

    with engine().connect() as connection, connection.begin():
        total = connection.execute(
            text("SELECT COUNT(*) FROM cadastro__turmas" + where),
            parameters,
        ).scalar_one()
        parameters.update({"limite": limite, "deslocamento": deslocamento})
        rows = (
            connection.execute(
                text(
                    SELECT_TURMA
                    + where
                    + " ORDER BY nome, id LIMIT :limite OFFSET :deslocamento"
                ),
                parameters,
            )
            .mappings()
            .all()
        )
    return [dict(row) for row in rows], total


def buscar_por_id(turma_id):
    if not isinstance(turma_id, str) or not turma_id:
        return None
    with engine().connect() as connection:
        return _buscar_por_id(connection, turma_id)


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


def atualizar(turma_id, dados):
    if not isinstance(turma_id, str) or not turma_id:
        return None
    campos = {"nome", "periodo"}
    if not dados or not set(dados).issubset(campos):
        raise ValueError("Atualização deve conter nome e/ou período")

    with engine().begin() as connection:
        if _buscar_por_id(connection, turma_id) is None:
            return None
        assignments = ", ".join(f"{field} = :{field}" for field in dados)
        parameters = dict(dados)
        parameters["id"] = turma_id
        connection.execute(
            text(f"UPDATE cadastro__turmas SET {assignments} WHERE id = :id"),
            parameters,
        )
        return _buscar_por_id(connection, turma_id)


def encerrar(turma_id):
    if not isinstance(turma_id, str) or not turma_id:
        return None
    with engine().begin() as connection:
        if _buscar_por_id(connection, turma_id) is None:
            return None
        connection.execute(
            text(
                """
                UPDATE cadastro__turmas
                SET status = :status
                WHERE id = :id
                """
            ),
            {"id": turma_id, "status": STATUS_ENCERRADA},
        )
        return _buscar_por_id(connection, turma_id)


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

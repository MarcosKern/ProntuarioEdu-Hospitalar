from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from prontuario_backend.config.database import engine

SELECT_MATRICULA = """
SELECT
    id,
    turma_id,
    aluno_id,
    ingressou_em,
    saiu_em,
    status,
    criado_em
FROM cadastro__turma_alunos
"""


def _buscar_por_id(connection, matricula_id):
    row = (
        connection.execute(
            text(SELECT_MATRICULA + " WHERE id = :id"),
            {"id": matricula_id},
        )
        .mappings()
        .one_or_none()
    )

    return dict(row) if row else None


def listar_ativas(turma_id):
    """
    Lista todas as matrículas ativas de uma turma.
    """

    if not isinstance(turma_id, str) or not turma_id:
        raise ValueError("ID da turma inválido.")

    with engine().connect() as connection:
        rows = (
            connection.execute(
                text(
                    SELECT_MATRICULA
                    + """
                    WHERE turma_id = :turma_id
                      AND status = 'ativo'
                      AND saiu_em IS NULL
                    ORDER BY ingressou_em, id
                    """
                ),
                {"turma_id": turma_id},
            )
            .mappings()
            .all()
        )

    return [dict(row) for row in rows]


def matricular(turma_id, aluno_id):
    """
    Insere um aluno em uma turma existente.
    """

    if not isinstance(turma_id, str) or not turma_id:
        raise ValueError("ID da turma inválido.")

    if not isinstance(aluno_id, str) or not aluno_id:
        raise ValueError("ID do aluno inválido.")

    matricula_id = str(uuid4())

    try:
        with engine().begin() as connection:
            # Verifica se a turma existe.
            turma = connection.execute(
                text(
                    """
                    SELECT 1
                    FROM cadastro__turmas
                    WHERE id = :id
                    """
                ),
                {"id": turma_id},
            ).scalar_one_or_none()

            if turma is None:
                raise ValueError("Turma não encontrada.")

            # Verifica se o aluno existe.
            aluno = connection.execute(
                text(
                    """
                    SELECT 1
                    FROM cadastro__usuarios
                    WHERE id = :id
                    """
                ),
                {"id": aluno_id},
            ).scalar_one_or_none()

            if aluno is None:
                raise ValueError("Aluno não encontrado.")

            # Insere a matrícula.
            connection.execute(
                text(
                    """
                    INSERT INTO cadastro__turma_alunos
                        (id, turma_id, aluno_id)
                    VALUES
                        (:id, :turma_id, :aluno_id)
                    """
                ),
                {
                    "id": matricula_id,
                    "turma_id": turma_id,
                    "aluno_id": aluno_id,
                },
            )

            return _buscar_por_id(connection, matricula_id)

    except IntegrityError as exc:
        codigo_erro = exc.orig.args[0] if exc.orig.args else None

        if codigo_erro == 1062:
            raise ValueError(
                "O aluno já possui uma matrícula ativa nesta turma."
            ) from exc

        raise


def encerrar(matricula_id, turma_id):
    """
    Encerra uma matrícula ativa, preservando seu histórico.
    """

    if not isinstance(matricula_id, str) or not matricula_id:
        raise ValueError("ID da matrícula inválido.")

    if not isinstance(turma_id, str) or not turma_id:
        raise ValueError("ID da turma inválido.")

    saida = datetime.now(UTC).replace(tzinfo=None)

    with engine().begin() as connection:
        resultado = connection.execute(
            text(
                """
                UPDATE cadastro__turma_alunos
                SET
                    saiu_em = :saida,
                    status = 'inativo'
                WHERE
                    id = :id
                    AND turma_id = :turma_id
                    AND saiu_em IS NULL
                    AND status = 'ativo'
                """
            ),
            {
                "id": matricula_id,
                "turma_id": turma_id,
                "saida": saida,
            },
        )

        if resultado.rowcount == 0:
            return None

        return _buscar_por_id(connection, matricula_id)

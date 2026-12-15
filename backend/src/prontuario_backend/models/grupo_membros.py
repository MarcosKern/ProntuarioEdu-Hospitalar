from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from prontuario_backend.config.database import engine

SELECT_MEMBRO = """
SELECT
    gm.id,
    gm.grupo_id,
    gm.aluno_id,
    gm.entrou_em,
    gm.saiu_em,
    gm.status,
    gm.criado_em
FROM cadastro__grupo_membros gm
"""


def _buscar_por_id(connection, membro_id, grupo_id):
    row = (
        connection.execute(
            text(
                SELECT_MEMBRO
                + """
                WHERE gm.id = :membro_id
                  AND gm.grupo_id = :grupo_id
                """
            ),
            {
                "membro_id": membro_id,
                "grupo_id": grupo_id,
            },
        )
        .mappings()
        .one_or_none()
    )

    return dict(row) if row else None


FILTRO_MEMBROS_ATIVOS = """
                    INNER JOIN cadastro__grupos_trabalho g
                        ON g.id = gm.grupo_id
                    INNER JOIN cadastro__turma_alunos ta
                        ON ta.turma_id = g.turma_id
                       AND ta.aluno_id = gm.aluno_id
                    WHERE gm.grupo_id = :grupo_id
                      AND gm.status = 'ativo'
                      AND gm.saiu_em IS NULL
                      AND g.status = 'ativo'
                      AND ta.status = 'ativo'
                      AND ta.saiu_em IS NULL
"""


def listar_ativos(grupo_id):
    itens, _ = _listar_ativos(grupo_id, None, 0)
    return itens


def listar_ativos_paginados(grupo_id, limite, deslocamento):
    return _listar_ativos(grupo_id, limite, deslocamento)


def _listar_ativos(grupo_id, limite, deslocamento):
    """Lista vínculos ativos de alunos com matrícula ativa na turma."""
    if not isinstance(grupo_id, str) or not grupo_id:
        raise ValueError("ID do grupo inválido.")

    params = {"grupo_id": grupo_id}
    consulta = SELECT_MEMBRO + FILTRO_MEMBROS_ATIVOS + " ORDER BY gm.entrou_em, gm.id"
    with engine().connect() as connection, connection.begin():
        if limite is not None:
            total = connection.execute(
                text(
                    "SELECT COUNT(*) FROM cadastro__grupo_membros gm "
                    + FILTRO_MEMBROS_ATIVOS
                ),
                params,
            ).scalar_one()
            consulta += " LIMIT :limite OFFSET :deslocamento"
            params.update(limite=limite, deslocamento=deslocamento)
        rows = connection.execute(text(consulta), params).mappings().all()

    itens = [dict(row) for row in rows]
    return itens, len(itens) if limite is None else total


def adicionar(grupo_id, aluno_id):
    """
    Adiciona um aluno ao grupo se ele possuir matrícula ativa
    na mesma turma do grupo.
    """

    if not isinstance(grupo_id, str) or not grupo_id:
        raise ValueError("ID do grupo inválido.")

    if not isinstance(aluno_id, str) or not aluno_id:
        raise ValueError("ID do aluno inválido.")

    membro_id = str(uuid4())

    try:
        with engine().begin() as connection:
            # Localiza e bloqueia o grupo.
            grupo = (
                connection.execute(
                    text(
                        """
                        SELECT id, turma_id
                        FROM cadastro__grupos_trabalho
                        WHERE id = :grupo_id
                          AND status = 'ativo'
                        FOR UPDATE
                        """
                    ),
                    {"grupo_id": grupo_id},
                )
                .mappings()
                .one_or_none()
            )

            if grupo is None:
                raise ValueError("Grupo não encontrado ou encerrado.")

            # Confere e bloqueia a matrícula ativa do aluno
            # na turma à qual o grupo pertence.
            matricula = (
                connection.execute(
                    text(
                        """
                        SELECT id
                        FROM cadastro__turma_alunos
                        WHERE turma_id = :turma_id
                          AND aluno_id = :aluno_id
                          AND status = 'ativo'
                          AND saiu_em IS NULL
                        ORDER BY ingressou_em DESC, id DESC
                        LIMIT 1
                        FOR UPDATE
                        """
                    ),
                    {
                        "turma_id": grupo["turma_id"],
                        "aluno_id": aluno_id,
                    },
                )
                .mappings()
                .one_or_none()
            )

            if matricula is None:
                raise ValueError("Aluno não possui matrícula ativa na turma do grupo.")

            # Insere o vínculo preservando os valores padrão do banco.
            connection.execute(
                text(
                    """
                    INSERT INTO cadastro__grupo_membros
                        (id, grupo_id, aluno_id)
                    VALUES
                        (:id, :grupo_id, :aluno_id)
                    """
                ),
                {
                    "id": membro_id,
                    "grupo_id": grupo_id,
                    "aluno_id": aluno_id,
                },
            )

            return _buscar_por_id(connection, membro_id, grupo_id)

    except IntegrityError as exc:
        codigo_erro = exc.orig.args[0] if exc.orig.args else None

        if codigo_erro == 1062:
            raise ValueError("O aluno já possui vínculo ativo neste grupo.") from exc

        raise


def encerrar(grupo_id, membro_id):
    """
    Encerra o vínculo de um membro no grupo,
    preservando o registro histórico.
    """

    if not isinstance(grupo_id, str) or not grupo_id:
        raise ValueError("ID do grupo inválido.")

    if not isinstance(membro_id, str) or not membro_id:
        raise ValueError("ID do membro inválido.")

    saida = datetime.now(UTC).replace(tzinfo=None)

    with engine().begin() as connection:
        # Confirma que o membro pertence ao grupo informado.
        membro = (
            connection.execute(
                text(
                    """
                    SELECT
                        gm.id,
                        gm.aluno_id,
                        g.turma_id
                    FROM cadastro__grupo_membros gm
                    INNER JOIN cadastro__grupos_trabalho g
                        ON g.id = gm.grupo_id
                    WHERE gm.id = :membro_id
                      AND gm.grupo_id = :grupo_id
                      AND gm.status = 'ativo'
                      AND gm.saiu_em IS NULL
                    FOR UPDATE
                    """
                ),
                {
                    "membro_id": membro_id,
                    "grupo_id": grupo_id,
                },
            )
            .mappings()
            .one_or_none()
        )

        if membro is None:
            return None

        # Bloqueia o registro de matrícula correspondente,
        # inclusive se ela já tiver sido encerrada.
        matricula = connection.execute(
            text(
                """
                SELECT id
                FROM cadastro__turma_alunos
                WHERE turma_id = :turma_id
                  AND aluno_id = :aluno_id
                ORDER BY ingressou_em DESC, id DESC
                LIMIT 1
                FOR UPDATE
                """
            ),
            {
                "turma_id": membro["turma_id"],
                "aluno_id": membro["aluno_id"],
            },
        ).scalar_one_or_none()

        if matricula is None:
            raise ValueError("Matrícula correspondente ao membro não encontrada.")

        # Encerra o vínculo sem excluir o registro.
        connection.execute(
            text(
                """
                UPDATE cadastro__grupo_membros
                SET
                    saiu_em = :saida,
                    status = 'inativo'
                WHERE id = :membro_id
                  AND grupo_id = :grupo_id
                  AND status = 'ativo'
                  AND saiu_em IS NULL
                """
            ),
            {
                "saida": saida,
                "membro_id": membro_id,
                "grupo_id": grupo_id,
            },
        )

        return _buscar_por_id(connection, membro_id, grupo_id)

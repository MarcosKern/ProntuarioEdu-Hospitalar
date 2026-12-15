from datetime import UTC, datetime

from sqlalchemy import text

from prontuario_backend.config.database import engine

DEFAULT_LIMIT = 20
MAX_LIMIT = 100
MAX_OFFSET = 100000


SELECT_ALOCACAO = """
SELECT
    id,
    paciente_id,
    atendimento_id,
    aluno_id,
    grupo_id,
    concedido_por,
    inicio_em,
    expira_em,
    revogado_em,
    motivo,
    criado_em
FROM cadastro__alocacoes_pacientes a
"""


PACIENTE_FICTICIO = """
    EXISTS (
        SELECT 1 FROM cadastro__pacientes p
        WHERE p.id = a.paciente_id AND p.ficticio = 1
    )
"""
VIGENCIA = """
    a.revogado_em IS NULL
    AND a.inicio_em <= :agora
    AND (a.expira_em IS NULL OR a.expira_em > :agora)
"""


def _agora_utc():
    """
    Retorna um instante UTC sem timezone,
    compatível com DATETIME(6) do MySQL.
    """
    return datetime.now(UTC).replace(tzinfo=None)


def _validar_paginacao(limite, deslocamento):
    if (
        isinstance(limite, bool)
        or not isinstance(limite, int)
        or not 1 <= limite <= MAX_LIMIT
    ):
        raise ValueError("Limite de paginação inválido.")

    if (
        isinstance(deslocamento, bool)
        or not isinstance(deslocamento, int)
        or not 0 <= deslocamento <= MAX_OFFSET
    ):
        raise ValueError("Deslocamento de paginação inválido.")


def buscar_por_id(alocacao_id):
    """
    Busca uma alocação pelo ID.

    Retorna o registro mesmo quando estiver expirado
    ou revogado, preservando o histórico.
    """
    if not isinstance(alocacao_id, str) or not alocacao_id:
        return None

    with engine().connect() as connection:
        row = (
            connection.execute(
                text(SELECT_ALOCACAO + " WHERE a.id = :id AND " + PACIENTE_FICTICIO),
                {"id": alocacao_id},
            )
            .mappings()
            .one_or_none()
        )

    return dict(row) if row else None


def listar_por_atendimento(
    atendimento_id,
    limite=DEFAULT_LIMIT,
    deslocamento=0,
    *,
    somente_vigentes=False,
):
    """
    Lista todas as concessões de um atendimento,
    incluindo vigentes, futuras, expiradas e revogadas.

    Com somente_vigentes, exclui concessões futuras, expiradas e revogadas.
    Retorna (lista, total).
    """
    if not isinstance(atendimento_id, str) or not atendimento_id:
        return [], 0

    _validar_paginacao(limite, deslocamento)

    filtro = " WHERE a.atendimento_id = :atendimento_id AND " + PACIENTE_FICTICIO
    parametros = {"atendimento_id": atendimento_id}
    if somente_vigentes:
        filtro += " AND " + VIGENCIA
        parametros["agora"] = _agora_utc()

    with engine().connect() as connection, connection.begin():
        total = connection.execute(
            text("SELECT COUNT(*) FROM cadastro__alocacoes_pacientes a " + filtro),
            parametros,
        ).scalar_one()
        rows = (
            connection.execute(
                text(
                    SELECT_ALOCACAO
                    + filtro
                    + " ORDER BY a.inicio_em DESC, a.id LIMIT :limite OFFSET :deslocamento"
                ),
                parametros | {"limite": limite, "deslocamento": deslocamento},
            )
            .mappings()
            .all()
        )

    return [dict(row) for row in rows], total


def listar_por_usuario(
    aluno_id,
    limite=DEFAULT_LIMIT,
    deslocamento=0,
):
    """
    Lista as participações vigentes de um aluno.

    Considera:
    - Concessões individuais.
    - Concessões realizadas para grupos dos quais
      o aluno ainda participa.
    - Matrícula ativa na turma do grupo.

    Não duplica concessões por JOIN.
    """
    if not isinstance(aluno_id, str) or not aluno_id:
        return [], 0

    _validar_paginacao(limite, deslocamento)

    agora = _agora_utc()

    filtro = (
        " WHERE "
        + PACIENTE_FICTICIO
        + " AND "
        + VIGENCIA
        + """
            AND (
                a.aluno_id = :aluno_id

                OR EXISTS (
                    SELECT 1
                    FROM cadastro__grupos_trabalho g

                    INNER JOIN cadastro__grupo_membros gm
                        ON gm.grupo_id = g.id

                    INNER JOIN cadastro__turma_alunos m
                        ON m.turma_id = g.turma_id
                        AND m.aluno_id = gm.aluno_id

                    WHERE
                        g.id = a.grupo_id
                        AND g.status = 'ativo'

                        AND gm.aluno_id = :aluno_id
                        AND gm.status = 'ativo'
                        AND gm.saiu_em IS NULL
                        AND gm.entrou_em <= :agora

                        AND m.status = 'ativo'
                        AND m.saiu_em IS NULL
                        AND m.ingressou_em <= :agora
                )
            )
    """
    )

    parametros = {
        "aluno_id": aluno_id,
        "agora": agora,
        "limite": limite,
        "deslocamento": deslocamento,
    }

    with engine().connect() as connection, connection.begin():
        total = connection.execute(
            text(
                """
                SELECT COUNT(*)
                FROM cadastro__alocacoes_pacientes a
                """
                + filtro
            ),
            {
                "aluno_id": aluno_id,
                "agora": agora,
            },
        ).scalar_one()

        rows = (
            connection.execute(
                text(
                    """
                    SELECT
                        a.id,
                        a.paciente_id,
                        a.atendimento_id,
                        a.aluno_id,
                        a.grupo_id,
                        a.concedido_por,
                        a.inicio_em,
                        a.expira_em,
                        a.revogado_em,
                        a.motivo,
                        a.criado_em
                    FROM cadastro__alocacoes_pacientes a
                    """
                    + filtro
                    + """
                    ORDER BY a.inicio_em DESC, a.id
                    LIMIT :limite OFFSET :deslocamento
                    """
                ),
                parametros,
            )
            .mappings()
            .all()
        )

    return [dict(row) for row in rows], total

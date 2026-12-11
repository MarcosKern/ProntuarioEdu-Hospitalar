from datetime import UTC, date, datetime

from sqlalchemy import text

from prontuario_backend.config.database import engine

DEFAULT_LIMIT = 20
MAX_LIMIT = 100
MAX_OFFSET = 100000


SELECT_AGENDAMENTOS = """
SELECT
    a.id,
    a.paciente_id,
    a.professor_responsavel_id,
    a.unidade_id,
    a.inicio_previsto_em,
    a.fim_previsto_em,
    a.status,
    a.atendimento_id,
    a.criado_em
FROM assistencial__agendamentos a
JOIN cadastro__pacientes p
    ON p.id = a.paciente_id
WHERE p.ficticio = 1
"""


def _buscar_por_id(connection, agendamento_id):
    resultado = (
        connection.execute(
            text(
                SELECT_AGENDAMENTOS
                + """
            AND a.id = :id
            """
            ),
            {"id": agendamento_id},
        )
        .mappings()
        .one_or_none()
    )

    return dict(resultado) if resultado else None


def buscar_por_id(agendamento_id):
    """
    Busca um agendamento pelo UUID.

    Somente retorna agendamentos vinculados
    a pacientes fictícios.
    """

    if not isinstance(agendamento_id, str) or not agendamento_id.strip():
        return None

    with engine().connect() as connection:
        return _buscar_por_id(connection, agendamento_id)


def _normalizar_data_hora(valor, campo):
    """
    Normaliza datas e horários para datetime sem timezone,
    utilizando UTC quando o valor recebido possuir timezone.
    """

    if isinstance(valor, datetime):
        resultado = valor

    elif isinstance(valor, date):
        resultado = datetime.combine(valor, datetime.min.time())

    elif isinstance(valor, str):
        try:
            resultado = datetime.fromisoformat(valor.strip().replace("Z", "+00:00"))
        except ValueError:
            raise ValueError(f"{campo} deve estar em um formato ISO válido") from None

    else:
        raise ValueError(f"{campo} deve ser uma data/hora válida")

    if resultado.tzinfo is not None:
        resultado = resultado.astimezone(UTC).replace(tzinfo=None)

    return resultado


def _validar_paginacao(limite, deslocamento):
    if (
        isinstance(limite, bool)
        or not isinstance(limite, int)
        or not 1 <= limite <= MAX_LIMIT
    ):
        raise ValueError("Limite deve ser um inteiro entre 1 e 100")

    if (
        isinstance(deslocamento, bool)
        or not isinstance(deslocamento, int)
        or not 0 <= deslocamento <= MAX_OFFSET
    ):
        raise ValueError("Deslocamento deve ser um inteiro entre 0 e 100000")


def _montar_filtros(paciente_id, de, ate, status):
    """
    Monta os filtros SQL e seus parâmetros.

    Os filtros são reutilizados tanto na contagem
    quanto na consulta dos registros.
    """

    filtros = []
    parametros = {}

    if paciente_id is not None:
        if not isinstance(paciente_id, str) or not paciente_id.strip():
            raise ValueError("Paciente inválido")

        filtros.append("AND a.paciente_id = :paciente_id")
        parametros["paciente_id"] = paciente_id

    if de is not None:
        inicio = _normalizar_data_hora(de, "Data inicial")

        filtros.append("AND a.inicio_previsto_em >= :de")
        parametros["de"] = inicio

    if ate is not None:
        fim = _normalizar_data_hora(ate, "Data final")

        filtros.append("AND a.inicio_previsto_em < :ate")
        parametros["ate"] = fim

    if de is not None and ate is not None:
        if parametros["de"] > parametros["ate"]:
            raise ValueError("A data inicial não pode ser posterior à data final")

    if status is not None:
        if not isinstance(status, str) or not status.strip():
            raise ValueError("Status inválido")

        filtros.append("AND a.status = :status")
        parametros["status"] = status.strip()

    return "\n".join(filtros), parametros


def listar(
    paciente_id=None,
    de=None,
    ate=None,
    status=None,
    limite=DEFAULT_LIMIT,
    deslocamento=0,
):
    """
    Lista agendamentos com filtros opcionais.

    Retorna:
        (lista_de_agendamentos, total_de_registros)

    O intervalo de datas utiliza [de, ate):
    inclui o limite inicial e exclui o final.
    """

    _validar_paginacao(limite, deslocamento)

    filtros, parametros = _montar_filtros(
        paciente_id,
        de,
        ate,
        status,
    )

    parametros_paginacao = parametros | {
        "limite": limite,
        "deslocamento": deslocamento,
    }

    with engine().connect() as connection, connection.begin():
        # Conta todos os registros que correspondem
        # aos filtros, sem considerar a paginação.

        total = connection.execute(
            text(
                """
                SELECT COUNT(*)
                FROM assistencial__agendamentos a
                JOIN cadastro__pacientes p
                    ON p.id = a.paciente_id
                WHERE p.ficticio = 1
                """
                + filtros
            ),
            parametros,
        ).scalar_one()

        # Busca somente os registros da página solicitada.

        resultados = (
            connection.execute(
                text(
                    SELECT_AGENDAMENTOS
                    + filtros
                    + """
                    ORDER BY
                        a.inicio_previsto_em,
                        a.id
                    LIMIT :limite
                    OFFSET :deslocamento
                    """
                ),
                parametros_paginacao,
            )
            .mappings()
            .all()
        )

    agendamentos = [dict(resultado) for resultado in resultados]

    return agendamentos, total

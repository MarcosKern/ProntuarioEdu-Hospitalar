from datetime import UTC, date, datetime
from decimal import Decimal, InvalidOperation
from uuid import uuid4

from sqlalchemy import text

from prontuario_backend.config.database import engine

SELECT_SINAL_VITAL = """
SELECT s.id, s.atendimento_id, s.registrado_por_usuario_id, s.medido_em,
       s.pas, s.pad, s.fc, s.fr, s.temperatura, s.spo2, s.glicemia,
       s.diurese, s.peso, s.altura, s.dor_num, s.observacoes, s.criado_em
FROM clinico__sinais_vitais s
JOIN cadastro__atendimentos a ON a.id = s.atendimento_id
JOIN cadastro__pacientes p ON p.id = a.paciente_id
"""

CAMPOS_DECIMAL = {
    "pas": (7, 2),
    "pad": (7, 2),
    "fc": (7, 2),
    "fr": (7, 2),
    "temperatura": (5, 2),
    "spo2": (5, 2),
    "glicemia": (8, 2),
    "diurese": (12, 2),
    "peso": (8, 2),
    "altura": (8, 2),
}


def _buscar_por_id(connection, sinal_vital_id):
    row = (
        connection.execute(
            text(SELECT_SINAL_VITAL + " WHERE s.id = :id AND p.ficticio = 1"),
            {"id": sinal_vital_id},
        )
        .mappings()
        .one_or_none()
    )
    return dict(row) if row else None


def buscar_por_id(sinal_vital_id):
    if not isinstance(sinal_vital_id, str) or not sinal_vital_id:
        return None
    with engine().connect() as connection:
        return _buscar_por_id(connection, sinal_vital_id)


def listar_por_atendimento(atendimento_id):
    if not isinstance(atendimento_id, str) or not atendimento_id:
        return []
    with engine().connect() as connection:
        rows = (
            connection.execute(
                text(
                    SELECT_SINAL_VITAL
                    + """
WHERE s.atendimento_id = :atendimento_id
  AND p.ficticio = 1
ORDER BY s.medido_em DESC, s.id
"""
                ),
                {"atendimento_id": atendimento_id},
            )
            .mappings()
            .all()
        )
    return [dict(row) for row in rows]


def listar_por_atendimento_paginada(
    atendimento_id,
    limite,
    deslocamento=0,
    medido_desde=None,
    medido_ate=None,
):
    if not isinstance(atendimento_id, str) or not atendimento_id:
        return [], 0
    _validar_paginacao(limite, deslocamento)
    where, filtros = _filtros_listagem(medido_desde, medido_ate)
    parametros = filtros | {
        "atendimento_id": atendimento_id,
        "limite": limite,
        "deslocamento": deslocamento,
    }

    with engine().connect() as connection, connection.begin():
        total = connection.execute(
            text(
                """
SELECT COUNT(*)
FROM clinico__sinais_vitais s
JOIN cadastro__atendimentos a ON a.id = s.atendimento_id
JOIN cadastro__pacientes p ON p.id = a.paciente_id
WHERE s.atendimento_id = :atendimento_id
  AND p.ficticio = 1
"""
                + where
            ),
            filtros | {"atendimento_id": atendimento_id},
        ).scalar_one()
        rows = (
            connection.execute(
                text(
                    SELECT_SINAL_VITAL
                    + """
WHERE s.atendimento_id = :atendimento_id
  AND p.ficticio = 1
"""
                    + where
                    + """
ORDER BY s.medido_em DESC, s.id
LIMIT :limite OFFSET :deslocamento
"""
                ),
                parametros,
            )
            .mappings()
            .all()
        )
    return [dict(row) for row in rows], total


def registrar(dados):
    if not isinstance(dados, dict):
        raise ValueError("Dados da aferição são obrigatórios")

    atendimento_id = dados.get("atendimento_id")
    usuario_id = dados.get("registrado_por_usuario_id")
    for campo, valor in (
        ("atendimento_id", atendimento_id),
        ("registrado_por_usuario_id", usuario_id),
    ):
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError(f"{campo} é obrigatório")

    medido_em = _normalizar_medido_em(dados.get("medido_em"))
    valores_decimais = {
        campo: _normalizar_decimal(campo, dados.get(campo), precisao, escala)
        for campo, (precisao, escala) in CAMPOS_DECIMAL.items()
    }
    dor_num = _normalizar_dor(dados.get("dor_num"))
    observacoes = _normalizar_observacoes(dados.get("observacoes"))

    _validar_limites(valores_decimais, dor_num)

    sinal_vital_id = str(uuid4())
    parametros = {
        "id": sinal_vital_id,
        "atendimento_id": atendimento_id,
        "registrado_por_usuario_id": usuario_id,
        "medido_em": medido_em,
        "dor_num": dor_num,
        "observacoes": observacoes,
    } | valores_decimais

    with engine().begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO clinico__sinais_vitais (
                    id, atendimento_id, registrado_por_usuario_id, medido_em,
                    pas, pad, fc, fr, temperatura, spo2, glicemia, diurese,
                    peso, altura, dor_num, observacoes
                )
                VALUES (
                    :id, :atendimento_id, :registrado_por_usuario_id, :medido_em,
                    :pas, :pad, :fc, :fr, :temperatura, :spo2, :glicemia,
                    :diurese, :peso, :altura, :dor_num, :observacoes
                )
                """
            ),
            parametros,
        )
        sinal_vital = _buscar_por_id(connection, sinal_vital_id)
        if sinal_vital is None:
            raise ValueError("Somente atendimentos fictícios podem receber aferições")
        return sinal_vital


def _normalizar_medido_em(valor):
    if isinstance(valor, datetime):
        medido_em = valor
    elif isinstance(valor, date):
        medido_em = datetime.combine(valor, datetime.min.time())
    elif isinstance(valor, str):
        texto = valor.strip()
        if not texto:
            raise ValueError("Medido em deve ser uma data/hora válida")
        try:
            medido_em = datetime.fromisoformat(texto.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError("Medido em deve estar no formato ISO.") from None
    else:
        raise ValueError("Medido em deve estar no formato ISO.")

    if medido_em.tzinfo is not None:
        medido_em = medido_em.astimezone(UTC).replace(tzinfo=None)
    return medido_em.replace(tzinfo=None)


def _normalizar_decimal(campo, valor, precisao, escala):
    if valor is None:
        return None
    if isinstance(valor, bool):
        raise ValueError(f"{campo} deve ser um número ou null")
    try:
        numero = Decimal(str(valor))
    except (InvalidOperation, ValueError):
        raise ValueError(f"{campo} deve ser um número ou null") from None
    if not numero.is_finite():
        raise ValueError(f"{campo} deve ser um número finito ou null")

    quantum = Decimal(1).scaleb(-escala)
    try:
        arredondado = numero.quantize(quantum)
    except InvalidOperation:
        raise ValueError(
            f"{campo} deve ter no máximo {escala} casas decimais"
        ) from None
    if arredondado != numero:
        raise ValueError(f"{campo} deve ter no máximo {escala} casas decimais")
    if abs(arredondado) >= Decimal(10) ** (precisao - escala):
        raise ValueError(f"{campo} excede a precisão permitida")
    return arredondado


def _normalizar_dor(valor):
    if valor is None:
        return None
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ValueError("dor_num deve ser um inteiro ou null")
    return valor


def _normalizar_observacoes(valor):
    if valor is not None and not isinstance(valor, str):
        raise ValueError("observacoes deve ser texto ou null")
    return valor


def _validar_limites(valores, dor_num):
    spo2 = valores["spo2"]
    if spo2 is not None and not 0 <= spo2 <= 100:
        raise ValueError("spo2 deve estar entre 0 e 100")
    if dor_num is not None and not 0 <= dor_num <= 10:
        raise ValueError("dor_num deve estar entre 0 e 10")
    if valores["peso"] is not None and valores["peso"] <= 0:
        raise ValueError("peso deve ser maior que zero")
    if valores["altura"] is not None and valores["altura"] <= 0:
        raise ValueError("altura deve ser maior que zero")


def _filtros_listagem(medido_desde, medido_ate):
    clauses = []
    parametros = {}
    if medido_desde is not None:
        parametros["medido_desde"] = _normalizar_medido_em(medido_desde)
        clauses.append("  AND s.medido_em >= :medido_desde")
    if medido_ate is not None:
        parametros["medido_ate"] = _normalizar_medido_em(medido_ate)
        clauses.append("  AND s.medido_em <= :medido_ate")
    return "".join(clause + "\n" for clause in clauses), parametros


def _validar_paginacao(limite, deslocamento):
    if (
        isinstance(limite, bool)
        or not isinstance(limite, int)
        or not 1 <= limite <= 100
    ):
        raise ValueError("Limite da listagem deve ser um inteiro entre 1 e 100")
    if (
        isinstance(deslocamento, bool)
        or not isinstance(deslocamento, int)
        or not 0 <= deslocamento <= 100000
    ):
        raise ValueError(
            "Deslocamento da listagem deve ser um inteiro entre 0 e 100000"
        )

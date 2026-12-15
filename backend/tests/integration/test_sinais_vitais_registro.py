from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from tests.schema import create_domain_tables

from prontuario_backend.config.database import engine
from prontuario_backend.models.atendimentos import criar as criar_atendimento
from prontuario_backend.models.sinais_vitais import (
    buscar_por_id,
    listar_por_atendimento,
    registrar,
)


@pytest.fixture
def sinais_vitais_schema(atendimentos_schema):
    db = engine()
    try:
        with db.begin() as connection:
            create_domain_tables(connection, "clinico__sinais_vitais")
        yield db
    finally:
        with db.begin() as connection:
            connection.execute(text("DROP TABLE IF EXISTS clinico__sinais_vitais"))


def inserir_paciente(connection):
    paciente_id = str(uuid4())
    connection.execute(
        text(
            """
            INSERT INTO cadastro__pacientes
                (id, identificador, nome, ficticio)
            VALUES
                (:id, :identificador, 'Paciente Teste', 1)
            """
        ),
        {
            "id": paciente_id,
            "identificador": f"PAC-{uuid4().hex[:12]}",
        },
    )
    return paciente_id


def inserir_usuario(connection):
    usuario_id = str(uuid4())
    connection.execute(
        text(
            """
            INSERT INTO cadastro__usuarios
                (id, nome, login, hash_senha, provedor, ativo)
            VALUES
                (:id, 'Autor Teste', :login, 'hash-teste', 'local', 1)
            """
        ),
        {
            "id": usuario_id,
            "login": f"autor-{uuid4().hex[:12]}",
        },
    )
    return usuario_id


def inserir_unidade(connection):
    unidade_id = str(uuid4())
    connection.execute(
        text(
            """
            INSERT INTO cadastro__unidades
                (id, codigo, nome, tipo)
            VALUES
                (:id, :codigo, 'Unidade Teste', 'hospitalar')
            """
        ),
        {
            "id": unidade_id,
            "codigo": f"UND-{uuid4().hex[:12]}",
        },
    )
    return unidade_id


def criar_atendimento_ficticio(db):
    with db.begin() as connection:
        paciente_id = inserir_paciente(connection)
        unidade_id = inserir_unidade(connection)
        usuario_id = inserir_usuario(connection)
    atendimento = criar_atendimento(
        {
            "paciente_id": paciente_id,
            "unidade_id": unidade_id,
            "tipo_atendimento": "internacao",
            "admissao_em": "2026-12-01T10:00:00Z",
            "criado_por_usuario_id": usuario_id,
        }
    )
    return atendimento, usuario_id


def test_registrar_e_consultar_afericao_com_precisao_decimal(sinais_vitais_schema):
    atendimento, usuario_id = criar_atendimento_ficticio(sinais_vitais_schema)

    registrado = registrar(
        {
            "atendimento_id": atendimento["id"],
            "registrado_por_usuario_id": usuario_id,
            "medido_em": "2026-12-01T10:30:00-03:00",
            "pas": "120.50",
            "pad": Decimal("80.25"),
            "fc": 72,
            "fr": "18.00",
            "temperatura": "36.75",
            "spo2": "98.50",
            "glicemia": "110.25",
            "diurese": "1250.50",
            "peso": "70.25",
            "altura": "1.75",
            "dor_num": 3,
            "observacoes": "Aferição fictícia",
        }
    )

    assert registrado["id"]
    assert registrado["atendimento_id"] == atendimento["id"]
    assert registrado["registrado_por_usuario_id"] == usuario_id
    assert registrado["medido_em"] == datetime(2026, 12, 1, 13, 30)
    assert registrado["pas"] == Decimal("120.50")
    assert registrado["pad"] == Decimal("80.25")
    assert registrado["fc"] == Decimal("72.00")
    assert registrado["fr"] == Decimal("18.00")
    assert registrado["temperatura"] == Decimal("36.75")
    assert registrado["spo2"] == Decimal("98.50")
    assert registrado["glicemia"] == Decimal("110.25")
    assert registrado["diurese"] == Decimal("1250.50")
    assert registrado["peso"] == Decimal("70.25")
    assert registrado["altura"] == Decimal("1.75")
    assert registrado["dor_num"] == 3
    assert registrado["observacoes"] == "Aferição fictícia"
    assert buscar_por_id(registrado["id"]) == registrado


def test_registrar_preserva_medidas_opcionais_ausentes(sinais_vitais_schema):
    atendimento, usuario_id = criar_atendimento_ficticio(sinais_vitais_schema)

    registrado = registrar(
        {
            "atendimento_id": atendimento["id"],
            "registrado_por_usuario_id": usuario_id,
            "medido_em": datetime(2026, 12, 1, 14, tzinfo=UTC),
        }
    )

    assert registrado["medido_em"] == datetime(2026, 12, 1, 14)
    for campo in (
        "pas",
        "pad",
        "fc",
        "fr",
        "temperatura",
        "spo2",
        "glicemia",
        "diurese",
        "peso",
        "altura",
        "dor_num",
        "observacoes",
    ):
        assert registrado[campo] is None


def test_listar_por_atendimento_ordena_e_isola_paciente(sinais_vitais_schema):
    atendimento_a, usuario_id = criar_atendimento_ficticio(sinais_vitais_schema)
    atendimento_b, _ = criar_atendimento_ficticio(sinais_vitais_schema)
    registros = [
        registrar(
            {
                "atendimento_id": atendimento_a["id"],
                "registrado_por_usuario_id": usuario_id,
                "medido_em": medido_em,
                "fc": fc,
            }
        )
        for medido_em, fc in (
            ("2026-12-01T09:00:00Z", 70),
            ("2026-12-01T11:00:00Z", 72),
            ("2026-12-01T11:00:00Z", 74),
        )
    ]
    outro = registrar(
        {
            "atendimento_id": atendimento_b["id"],
            "registrado_por_usuario_id": usuario_id,
            "medido_em": "2026-12-01T12:00:00Z",
            "fc": 80,
        }
    )

    encontrados = listar_por_atendimento(atendimento_a["id"])
    esperados = sorted(
        sorted(registros, key=lambda registro: registro["id"]),
        key=lambda registro: registro["medido_em"],
        reverse=True,
    )
    assert encontrados == esperados
    assert outro["id"] not in {registro["id"] for registro in encontrados}
    assert listar_por_atendimento(str(uuid4())) == []


@pytest.mark.parametrize(
    "campo",
    [
        "pas",
        "pad",
        "fc",
        "fr",
        "temperatura",
        "spo2",
        "glicemia",
        "diurese",
        "peso",
        "altura",
    ],
)
def test_registrar_recusa_arredondamento_decimal(
    sinais_vitais_schema,
    campo,
):
    atendimento, usuario_id = criar_atendimento_ficticio(sinais_vitais_schema)
    dados = {
        "atendimento_id": atendimento["id"],
        "registrado_por_usuario_id": usuario_id,
        "medido_em": "2026-12-01T10:00:00Z",
        campo: "1.234",
    }

    with pytest.raises(ValueError, match="casas decimais"):
        registrar(dados)


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("spo2", "-0.01"),
        ("spo2", "100.01"),
        ("dor_num", -1),
        ("dor_num", 11),
        ("peso", "0"),
        ("altura", "-0.01"),
    ],
)
def test_registrar_valida_limites_do_ddl(
    sinais_vitais_schema,
    campo,
    valor,
):
    atendimento, usuario_id = criar_atendimento_ficticio(sinais_vitais_schema)

    with pytest.raises(ValueError):
        registrar(
            {
                "atendimento_id": atendimento["id"],
                "registrado_por_usuario_id": usuario_id,
                "medido_em": "2026-12-01T10:00:00Z",
                campo: valor,
            }
        )


@pytest.mark.parametrize("campo_fk", ["atendimento_id", "registrado_por_usuario_id"])
def test_registrar_rejeita_fk_ausente(sinais_vitais_schema, campo_fk):
    atendimento, usuario_id = criar_atendimento_ficticio(sinais_vitais_schema)
    dados = {
        "atendimento_id": atendimento["id"],
        "registrado_por_usuario_id": usuario_id,
        "medido_em": "2026-12-01T10:00:00Z",
    }
    dados[campo_fk] = str(uuid4())

    with pytest.raises(IntegrityError):
        registrar(dados)


def test_registrar_nao_persiste_afericao_de_paciente_nao_ficticio(sinais_vitais_schema):
    atendimento, usuario_id = criar_atendimento_ficticio(sinais_vitais_schema)
    with sinais_vitais_schema.begin() as connection:
        connection.execute(
            text("UPDATE cadastro__pacientes SET ficticio = 0 WHERE id = :id"),
            {"id": atendimento["paciente_id"]},
        )

    with pytest.raises(ValueError, match="atendimentos fictícios"):
        registrar(
            {
                "atendimento_id": atendimento["id"],
                "registrado_por_usuario_id": usuario_id,
                "medido_em": "2026-11-18T12:30:00+00:00",
            }
        )

    with sinais_vitais_schema.connect() as connection:
        total = connection.execute(
            text(
                "SELECT COUNT(*) FROM clinico__sinais_vitais WHERE atendimento_id = :id"
            ),
            {"id": atendimento["id"]},
        ).scalar_one()
    assert total == 0

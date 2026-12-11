from uuid import uuid4

import pytest
from sqlalchemy import text
from tests.schema import create_domain_tables

from prontuario_backend.config.database import engine
from prontuario_backend.models.grupo_membros import (
    adicionar,
    encerrar,
    listar_ativos,
)
from prontuario_backend.models.grupos import criar as criar_grupo
from prontuario_backend.models.matriculas import (
    encerrar as encerrar_matricula,
)
from prontuario_backend.models.matriculas import (
    matricular,
)
from prontuario_backend.models.turmas import criar as criar_turma


@pytest.fixture
def contexto_grupo_membros(application_schema):
    """
    Prepara duas turmas, dois alunos, dois grupos
    e as tabelas necessárias para os testes.
    """

    professor_id = str(uuid4())
    aluno_id = str(uuid4())
    outro_aluno_id = str(uuid4())

    turma_id = None
    outra_turma_id = None

    try:
        # Cria as tabelas do domínio deste card.
        with engine().begin() as connection:
            create_domain_tables(
                connection,
                "cadastro__grupos_trabalho",
                "cadastro__grupo_membros",
            )

            # Cria os usuários necessários.
            connection.execute(
                text(
                    """
                    INSERT INTO cadastro__usuarios
                        (id, nome, login, provedor)
                    VALUES
                        (:professor_id, 'Professor Teste',
                         :professor_login, 'externo'),
                        (:aluno_id, 'Aluno Teste',
                         :aluno_login, 'externo'),
                        (:outro_aluno_id, 'Outro Aluno Teste',
                         :outro_aluno_login, 'externo')
                    """
                ),
                {
                    "professor_id": professor_id,
                    "professor_login": f"professor-{uuid4().hex}",
                    "aluno_id": aluno_id,
                    "aluno_login": f"aluno-{uuid4().hex}",
                    "outro_aluno_id": outro_aluno_id,
                    "outro_aluno_login": f"outro-aluno-{uuid4().hex}",
                },
            )

        # Cria a primeira turma.
        turma = criar_turma(
            {
                "codigo": f"TURMA-{uuid4().hex[:12]}",
                "nome": "Turma de Teste",
                "professor_id": professor_id,
                "periodo": "2026/2",
            }
        )

        turma_id = turma["id"]

        # Cria a segunda turma.
        outra_turma = criar_turma(
            {
                "codigo": f"TURMA-{uuid4().hex[:12]}",
                "nome": "Outra Turma de Teste",
                "professor_id": professor_id,
                "periodo": "2026/2",
            }
        )

        outra_turma_id = outra_turma["id"]

        # Cria dois grupos na primeira turma.
        grupo = criar_grupo(
            {
                "turma_id": turma_id,
                "nome": "Grupo de Teste",
                "criado_por": professor_id,
            }
        )

        outro_grupo = criar_grupo(
            {
                "turma_id": turma_id,
                "nome": "Segundo Grupo de Teste",
                "criado_por": professor_id,
            }
        )

        yield {
            "professor_id": professor_id,
            "aluno_id": aluno_id,
            "outro_aluno_id": outro_aluno_id,
            "turma_id": turma_id,
            "outra_turma_id": outra_turma_id,
            "grupo_id": grupo["id"],
            "outro_grupo_id": outro_grupo["id"],
        }

    finally:
        # Remove primeiro os registros dependentes.
        with engine().begin() as connection:
            if turma_id or outra_turma_id:
                connection.execute(
                    text(
                        """
                        DELETE FROM cadastro__grupo_membros
                        WHERE grupo_id IN (
                            SELECT id
                            FROM cadastro__grupos_trabalho
                            WHERE turma_id IN (:turma_id, :outra_turma_id)
                        )
                        """
                    ),
                    {
                        "turma_id": turma_id,
                        "outra_turma_id": outra_turma_id,
                    },
                )

                connection.execute(
                    text(
                        """
                        DELETE FROM cadastro__grupos_trabalho
                        WHERE turma_id IN (:turma_id, :outra_turma_id)
                        """
                    ),
                    {
                        "turma_id": turma_id,
                        "outra_turma_id": outra_turma_id,
                    },
                )

                connection.execute(
                    text(
                        """
                        DELETE FROM cadastro__turma_alunos
                        WHERE turma_id IN (:turma_id, :outra_turma_id)
                        """
                    ),
                    {
                        "turma_id": turma_id,
                        "outra_turma_id": outra_turma_id,
                    },
                )

                connection.execute(
                    text(
                        """
                        DELETE FROM cadastro__turmas
                        WHERE id IN (:turma_id, :outra_turma_id)
                        """
                    ),
                    {
                        "turma_id": turma_id,
                        "outra_turma_id": outra_turma_id,
                    },
                )

            connection.execute(
                text(
                    """
                    DELETE FROM cadastro__usuarios
                    WHERE id IN (
                        :professor_id,
                        :aluno_id,
                        :outro_aluno_id
                    )
                    """
                ),
                {
                    "professor_id": professor_id,
                    "aluno_id": aluno_id,
                    "outro_aluno_id": outro_aluno_id,
                },
            )

        with engine().begin() as connection:
            connection.execute(text("DROP TABLE IF EXISTS cadastro__grupo_membros"))
            connection.execute(text("DROP TABLE IF EXISTS cadastro__grupos_trabalho"))


def test_adicionar_aluno_com_matricula_ativa(contexto_grupo_membros):
    dados = contexto_grupo_membros

    matricular(dados["turma_id"], dados["aluno_id"])

    membro = adicionar(
        dados["grupo_id"],
        dados["aluno_id"],
    )

    assert membro is not None
    assert membro["grupo_id"] == dados["grupo_id"]
    assert membro["aluno_id"] == dados["aluno_id"]
    assert membro["status"] == "ativo"
    assert membro["saiu_em"] is None
    assert membro["entrou_em"] is not None


def test_listar_ativos_retorna_membros_do_grupo(contexto_grupo_membros):
    dados = contexto_grupo_membros

    matricular(dados["turma_id"], dados["aluno_id"])

    membro = adicionar(
        dados["grupo_id"],
        dados["aluno_id"],
    )

    resultado = listar_ativos(dados["grupo_id"])

    assert len(resultado) == 1
    assert resultado[0]["id"] == membro["id"]


def test_nao_listar_membro_com_matricula_encerrada(contexto_grupo_membros):
    dados = contexto_grupo_membros

    matricula = matricular(
        dados["turma_id"],
        dados["aluno_id"],
    )

    adicionar(
        dados["grupo_id"],
        dados["aluno_id"],
    )

    encerrar_matricula(
        matricula["id"],
        dados["turma_id"],
    )

    resultado = listar_ativos(dados["grupo_id"])

    assert resultado == []


def test_nao_adicionar_aluno_de_outra_turma(contexto_grupo_membros):
    dados = contexto_grupo_membros

    matricular(
        dados["outra_turma_id"],
        dados["outro_aluno_id"],
    )

    with pytest.raises(ValueError, match="matrícula ativa"):
        adicionar(
            dados["grupo_id"],
            dados["outro_aluno_id"],
        )


def test_nao_adicionar_aluno_com_matricula_encerrada(
    contexto_grupo_membros,
):
    dados = contexto_grupo_membros

    matricula = matricular(
        dados["turma_id"],
        dados["aluno_id"],
    )

    encerrar_matricula(
        matricula["id"],
        dados["turma_id"],
    )

    with pytest.raises(ValueError, match="matrícula ativa"):
        adicionar(
            dados["grupo_id"],
            dados["aluno_id"],
        )


def test_impedir_membro_ativo_duplicado(contexto_grupo_membros):
    dados = contexto_grupo_membros

    matricular(
        dados["turma_id"],
        dados["aluno_id"],
    )

    primeiro = adicionar(
        dados["grupo_id"],
        dados["aluno_id"],
    )

    with pytest.raises(ValueError, match="vínculo ativo"):
        adicionar(
            dados["grupo_id"],
            dados["aluno_id"],
        )

    resultado = listar_ativos(dados["grupo_id"])

    assert len(resultado) == 1
    assert resultado[0]["id"] == primeiro["id"]


def test_encerrar_membro_preserva_historico(contexto_grupo_membros):
    dados = contexto_grupo_membros

    matricular(
        dados["turma_id"],
        dados["aluno_id"],
    )

    membro = adicionar(
        dados["grupo_id"],
        dados["aluno_id"],
    )

    encerrado = encerrar(
        dados["grupo_id"],
        membro["id"],
    )

    assert encerrado is not None
    assert encerrado["id"] == membro["id"]
    assert encerrado["status"] == "inativo"
    assert encerrado["saiu_em"] is not None

    # O membro encerrado não aparece mais na listagem ativa.
    assert listar_ativos(dados["grupo_id"]) == []

    # O registro antigo continua armazenado.
    with engine().connect() as connection:
        historico = (
            connection.execute(
                text(
                    """
                    SELECT id, status, saiu_em
                    FROM cadastro__grupo_membros
                    WHERE id = :membro_id
                    """
                ),
                {"membro_id": membro["id"]},
            )
            .mappings()
            .one_or_none()
        )

    assert historico is not None
    assert historico["id"] == membro["id"]
    assert historico["status"] == "inativo"
    assert historico["saiu_em"] is not None


def test_nao_encerrar_membro_de_outro_grupo(contexto_grupo_membros):
    dados = contexto_grupo_membros

    matricular(
        dados["turma_id"],
        dados["aluno_id"],
    )

    membro = adicionar(
        dados["grupo_id"],
        dados["aluno_id"],
    )

    resultado = encerrar(
        dados["outro_grupo_id"],
        membro["id"],
    )

    assert resultado is None

    # O vínculo original continua ativo.
    membros = listar_ativos(dados["grupo_id"])

    assert len(membros) == 1
    assert membros[0]["id"] == membro["id"]


def test_permitir_nova_entrada_apos_saida(contexto_grupo_membros):
    dados = contexto_grupo_membros

    matricular(
        dados["turma_id"],
        dados["aluno_id"],
    )

    primeiro = adicionar(
        dados["grupo_id"],
        dados["aluno_id"],
    )

    encerrar(
        dados["grupo_id"],
        primeiro["id"],
    )

    segundo = adicionar(
        dados["grupo_id"],
        dados["aluno_id"],
    )

    assert segundo is not None
    assert segundo["id"] != primeiro["id"]
    assert segundo["status"] == "ativo"

    membros_ativos = listar_ativos(dados["grupo_id"])

    assert len(membros_ativos) == 1
    assert membros_ativos[0]["id"] == segundo["id"]

    # Os dois registros devem continuar no histórico.
    with engine().connect() as connection:
        historico = (
            connection.execute(
                text(
                    """
                    SELECT id, status, saiu_em
                    FROM cadastro__grupo_membros
                    WHERE grupo_id = :grupo_id
                      AND aluno_id = :aluno_id
                    ORDER BY entrou_em, id
                    """
                ),
                {
                    "grupo_id": dados["grupo_id"],
                    "aluno_id": dados["aluno_id"],
                },
            )
            .mappings()
            .all()
        )

    assert len(historico) == 2

    assert historico[0]["id"] == primeiro["id"]
    assert historico[0]["status"] == "inativo"
    assert historico[0]["saiu_em"] is not None

    assert historico[1]["id"] == segundo["id"]
    assert historico[1]["status"] == "ativo"
    assert historico[1]["saiu_em"] is None

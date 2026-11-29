---
name: padronizacao
description: Varre a main do ProntuarioEdu-Hospitalar e aplica os padrões do projeto a código, testes, Swagger, documentação e configuração em uma branch de trabalho. Use para padronizar o repositório ou conferir aderência aos padrões.
---

# Padronização do ProntuarioEdu-Hospitalar

Por padrão, examine a `main` remota atual e corrija desvios verificáveis. Se o pedido for somente de análise, entregue os achados. Use [referências e critérios](references/padroes.md) para decidir quais mudanças se enquadram na padronização.

## 1. Identificar a base

1. No checkout existente, leia `AGENTS.md` e confira `git status --short --branch`. Leia instruções adicionais das pastas em que trabalhar.
2. Rode `git fetch origin main` e registre o SHA com `git rev-parse FETCH_HEAD`. Com a área de trabalho limpa, crie uma branch de trabalho a partir desse SHA, por exemplo `git switch -c refactor/padronizacao-<sha-curto> <sha-base>`. Para pedidos somente de análise, use o inventário com `--ref`, `git ls-tree` e `git show`. Quando precisar de Ruff ou pytest no commit remoto, use uma branch temporária somente com a área de trabalho limpa.
3. Se houver alterações locais, preserve-as. Faça as leituras da referência remota e deixe a aplicação aguardando se a troca de branch interferir no trabalho existente. Se o fetch falhar, informe a causa e identifique a referência local usada, se houver.
4. Preserve o histórico e as regras de publicação de `AGENTS.md`. Criar a branch de trabalho independe de autorização. Commit, push e merge seguem as autorizações e os requisitos do repositório.

Se a skill ainda estiver apenas na branch atual, mantenha uma cópia temporária de `references/` e `scripts/` antes de trocar de branch. O inventário e as verificações devem apontar para o checkout da base escolhida.

## 2. Varrer e decidir

| Ordem | Superfície | Como localizar desvios |
| --- | --- | --- |
| 1 | Arquivos rastreados | Use o relatório de inventário e links locais abaixo. Consulte `git ls-files` por pasta ou extensão quando precisar dos nomes. |
| 2 | Python, scripts e migrations | Use Ruff com a configuração e versão do projeto. Leia apenas os trechos indicados e os arquivos de entrada necessários para confirmar o efeito. |
| 3 | Testes e Swagger | Compare registro de routers, DTOs, erros e escopos com `tests/contract/test_openapi.py` e o guia de contratos. Inspecione casos de regressão dos recursos que divergirem. |
| 4 | Markdown, CI, Compose, SQL e outros arquivos | Confira fonte principal, links, exemplos, comandos e divergências de configuração. Preserve decisões e histórico. |

Na raiz, rode o inventário de leitura:

```bash
python3 .agents/skills/padronizacao/scripts/varrer.py
```

O script conta os arquivos rastreados por área e aponta destinos relativos ausentes nos links Markdown simples. Use `--ref <sha-base>` para ler o commit e seus destinos rastreados sem trocar o checkout. Confira as âncoras e os outros formatos de link nos documentos que tocar.

Em `backend/`, com o ambiente Python 3.12 e o Ruff fixado em `requirements-dev.txt`:

```bash
.venv/bin/python -m ruff check --output-format concise src tests scripts migrations ../.devcontainer ../.agents
.venv/bin/python -m ruff format --check src tests scripts migrations ../.devcontainer ../.agents
```

Use as saídas para localizar os arquivos. Se o inventário encontrar Python fora desses caminhos, avalie-o conforme a configuração daquela área. Agrupe achados repetidos. Comece por `rg -n`, leitura de trechos e `git diff --stat`. Leia arquivos inteiros apenas quando o contexto local for insuficiente. Consulte um exemplo vigente por padrão, em vez de carregar todos os guias ou o DDL completo. Limite a saída de logs e mantenha o total e os caminhos dos achados.

## 3. Aplicar correções

- Corrija formato e imports com Ruff nos arquivos apontados. Revise as correções antes de aceitar. Use ajustes manuais pequenos para código duplicado, nomes, organização ou documentação, conforme os critérios da referência.
- Use o comportamento já estabelecido como ponto de partida. Preserve assinaturas, caminhos e métodos HTTP, `operationId`, campos de entrada e saída, escopos, acesso por ambiente, regras de persistência e cobertura.
- Se o desvio revelar um bug cuja correção depende de mudar o contrato ou uma regra de negócio, registre arquivo, efeito e proposta. Continue aplicando as correções separáveis que preservam comportamento.
- Passe por todas as superfícies da tabela. Se uma área já estiver conforme, siga para a próxima. Evite ajustes cosméticos em arquivos gerados, históricos ou dependências apenas para aumentar o diff.

## 4. Verificar e entregar

1. Revise `git diff --check`, o resumo e os trechos alterados. Repita as verificações que apontaram desvios. Considere os arquivos novos da proposta, inclusive os que ainda não constam no inventário.
2. Para alterações Python executáveis, valide os casos afetados. Para mudanças de rotas e Swagger, rode `tests/contract` e compare o OpenAPI gerado com a base. Compare por método e caminho, identificador, autenticação, parâmetros e corpos, schemas e respostas de sucesso. Explique qualquer diferença intencional de documentação.
3. Para SQL, transações, fixtures de schema ou incerteza sobre o impacto, valide em MySQL 8.4 descartável conforme `backend/tests/README.md`. Confirme o isolamento e o valor de `MYSQL_TEST_ALLOW_RESET` antes de rodar. Se o ambiente estiver indisponível, registre a pendência. Em testes sem banco, mantenha `MYSQL_TEST_URL` e `MYSQL_TEST_ALLOW_RESET` vazios.
4. Entregue o SHA base, a branch da proposta, um resumo por área, resultados das verificações e achados pendentes com caminho e linha. Informe testes pulados e não executados separadamente. Se a segunda varredura não encontrar novos desvios, encerre com a evidência.

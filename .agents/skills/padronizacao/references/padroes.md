# Padrões de arquivos

Consulte a linha da área em revisão. O código e os contratos vigentes fornecem evidência do comportamento atual. A política e as decisões aprovadas estão em [AGENTS.md](../../../../AGENTS.md) e nas [ADRs](../../../../docs/adr/README.md). Uma divergência entre código e decisão precisa de diagnóstico antes de alterar qualquer um deles.

| Área | Padrão verificável | Referência primária |
| --- | --- | --- |
| Código Python | Python 3.12, imports e formato Ruff com as regras locais. Use nomes consistentes com o recurso e funções curtas e explícitas. Consolide repetição real e preserve as assinaturas usadas pelos chamadores. | [Configuração Ruff e pytest](../../../../backend/pyproject.toml), [versões de desenvolvimento](../../../../backend/requirements-dev.txt) |
| MVC | Models cuidam de persistência e transações. Controllers coordenam operações e permissões. Views validam entradas, definem campos públicos e montam respostas. Rotas declaram HTTP e chamam Controllers. | [Arquitetura](../../../../docs/architecture.md), [Desenvolvimento](../../../../backend/docs/DESENVOLVIMENTO.md) |
| Rotas e Swagger | Preserve método, caminho e `operation_id`. Consulte o inventário de operações. Agrupe prefixo e tag comuns no router. Dê nome e descrição às tags e declare resumo, descrição, modelo de resposta, escopos e erros reais por operação. | [Configuração Swagger](../../../../backend/src/prontuario_backend/config/swagger.py), [router de unidades](../../../../backend/src/prontuario_backend/routes/unidades.py), [inventário OpenAPI](../../../../backend/tests/contract/test_openapi.py) |
| Contratos de dados | Erros usam o envelope compartilhado. Listagens têm ordem estável e paginação de acordo com o contrato vigente. PATCH distingue campos omitidos de `null` explícito, e 204 tem corpo vazio. Use exemplos sintéticos válidos e explique restrições que dependem do banco. | [Contratos HTTP](../../../../backend/docs/CONTRATOS.md), [respostas de erro](../../../../backend/src/prontuario_backend/views/errors.py), [paginação](../../../../backend/src/prontuario_backend/views/pagination.py) |
| Segurança e ambientes | Verifique o controle de acesso na rota e nos testes. Mantenha Swagger, JSON OpenAPI e os catálogos restritos aos ambientes aprovados. Preserve a organização MVC, a autenticação local, os escopos e os controles de acesso. | [Registro dos routers](../../../../backend/src/prontuario_backend/main.py), [Autenticação](../../../../backend/docs/AUTENTICACAO.md), [Segurança](../../../../backend/docs/SEGURANCA.md) |
| Testes | Use `test_*.py` e nomes que indiquem comportamento. Unitários verificam regras isoladas, contratos verificam HTTP e OpenAPI e integração verifica a persistência real. Reaproveite fixtures. Mantenha cobertura de sucesso, erros, permissões e casos limites relevantes. | [Guia de testes](../../../../backend/tests/README.md), [fixtures](../../../../backend/tests/conftest.py) |
| SQL e migrations | Use parâmetros nomeados e colunas explícitas nos Models. Preserve filtros, chaves, ordem das escritas e limites de transação. O DDL de domínio e as migrations técnicas têm responsabilidades próprias. As fixtures extraem as tabelas necessárias do SQL oficial. | [DDL MySQL](../../../../backend/docs/database/prontuarioedu_mysql.sql), [sessões e transações](../../../../backend/docs/DESENVOLVIMENTO.md#sessões-e-transações) |
| Markdown e exemplos | Use português brasileiro, um título principal e hierarquia clara. Use links relativos para arquivos do repo, blocos com linguagem e exemplos que correspondam às rotas ou schemas. Mantenha cada instrução de operação em seu documento responsável. | [Índice técnico](../../../../docs/README.md), [roteiro do backend](../../../../backend/README.md), [exportação OpenAPI](../../../../contracts/README.md) |
| CI e configuração | Alinhe comandos e caminhos de Ruff, pytest e Python com a CI. Preserve nomes de checks, permissões, portas, variáveis, locks, versões e isolamento de Compose. Em YAML, TOML e JSON, siga a estrutura do arquivo vizinho e confirme a sintaxe após mexer. | [Backend validation](../../../../.github/workflows/backend.yml), [governança](../../../../docs/repository-governance.md), [Compose de teste](../../../../backend/compose.test.yaml) |

## Como decidir

| Caso | Ação |
| --- | --- |
| Formato ou imports fora do padrão | Aplique Ruff e confira o diff. |
| Instruções duplicadas ou link quebrado | Preserve a fonte principal, ajuste a referência e confira o destino. |
| Swagger diverge da API | Confirme o comportamento com a implementação e testes. Alinhe a documentação e avalie o impacto em clientes que geram código a partir do OpenAPI. |
| Cobertura duplicada | Consolide as verificações comuns. Preserve assertivas específicas, como restrições de entrada, escopos e retorno sem corpo. |
| Ajuste aparentemente simples altera uma regra pública | Registre a divergência com evidência e mantenha a mudança de comportamento fora da padronização até ter escopo para ela. |

O código gera o OpenAPI e os documentos descrevem seu uso. ADRs, histórico, diagrama derivado e artefatos exportados mantêm suas fontes próprias. Evite alterações em arquivos privados, credenciais, volumes, histórico Git e caches.

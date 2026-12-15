# Contratos HTTP e validação

As Views Pydantic descrevem os dados aceitos e os campos públicos das respostas. Rotas usam esses contratos para validar chamadas e gerar OpenAPI; Controllers coordenam a operação e Models consultam o MySQL. A validação acontece antes de executar a lógica da operação. Autenticação e autorização continuam obrigatórias nas rotas protegidas.

## Onde consultar o OpenAPI

Em desenvolvimento e testes, abra `/docs` para usar o Swagger ou `/openapi.json` para ler o contrato gerado pelo FastAPI. O guia de execução explica [como autenticar e fazer uma chamada](../README.md#5-abrir-e-usar-o-swagger). As rotas de Unidades, Contextos assistenciais, Medicamentos, Turmas e Leitos ficam desabilitadas em produção. Pacientes têm Model de persistência e ainda não possuem rotas HTTP.

## Entradas da autenticação

| Contrato | Campos e limites |
| --- | --- |
| `LoginRequest` | Formulário URL-encoded: `grant_type=password`, `username` de 1 a 150 caracteres e `password` de 1 a 128; `scope` opcional, até 512 |
| `RefreshRequest` | JSON: `refresh_token` de 1 a 200 caracteres e `scope` opcional, até 512; padrão `identity:read` |
| `PasswordChangeRequest` | JSON: `current_password` de 1 a 128 caracteres e `new_password` de 12 a 128 |

Campos desconhecidos são recusados. Um campo como `admin`, `user_id` ou `role` não pode ser adicionado à requisição para definir identidade ou conceder permissões. Os limites de entrada não substituem a verificação da senha, do token ou das concessões no banco.

O formulário de login aceita `client_id` e `client_secret` somente vazios, para compatibilidade com a interface Swagger. Campo repetido, UTF-8 inválido, formulário incompleto, tipo de concessão diferente ou campo não suportado recebe **400**. O tipo de conteúdo deve ser `application/x-www-form-urlencoded` (aceita variações de maiúsculas/minúsculas e parâmetro de charset); enviar JSON ao login recebe **415**.

JSON malformado, campo obrigatório ausente, tipo/tamanho inválido ou propriedade extra nas entradas JSON recebe **422**. Credenciais ou sessão inválidas continuam recebendo **401**. Uma mudança relevante para os clientes é que login estruturalmente inválido recebe 400; uma credencial com formato válido, mas incorreta, recebe 401. Consulte as rotas e o fluxo de tokens em [autenticação](AUTENTICACAO.md).

## Respostas e campos públicos

- `IdentityResponse` e `AdministratorResponse` usam UUID para os identificadores. No JSON eles continuam sendo strings, declaradas como `format: uuid` no OpenAPI.
- `HealthResponse` representa somente o sucesso: `status=ok` e `database=ok`. Indisponibilidade usa a resposta de erro 503.
- `TokenResponse` exige `expires_in` positivo e mantém `token_type=bearer`.
- `SessionResponse` contém identidade, expiração e indicação de renovação, sem retornar tokens.

As rotas mantêm `response_model` para filtrar dados segundo a View. Não retorne Models completos do banco nem campos como hash de senha. Falha na validação da resposta do servidor resulta em 500 sanitizado, sem devolver o objeto inválido ou valores privados.

## Envelope de erro da aplicação

Handlers e middleware compartilham `views/errors.py::error_body`, que produz `ErrorResponse`. Os códigos existentes foram mantidos.

| Campo | Significado |
| --- | --- |
| `error.code` | Código estável para tratamento pelo cliente |
| `error.request_id` | UUID da requisição, igual ao header `X-Request-ID` |
| `error.message` | Mensagem textual opcional; não contém corpo, tokens, SQL ou exceções internas |

Erros de validação não incluem os valores recebidos. Detalhes HTTP que não sejam mensagens textuais são substituídos por mensagem genérica, preservando o código de status. Ao criar novos Controllers, use mensagens públicas estáticas; não passe `str(exception)`, credenciais ou registros em `HTTPException.detail`.

| Situação | HTTP | `error.code` |
| --- | --- | --- |
| Formulário/requisição inválida | 400 | `http_400` |
| Credencial, token ou sessão inválida | 401 | `http_401` |
| Escopo/permissão insuficiente | 403 | `http_403` |
| Recurso ou rota inexistente / método não aceito | 404 / 405 | `http_404` / `http_405` |
| Código já cadastrado para unidades ou contextos | 409 | `http_409` |
| Corpo acima do limite | 413 | `body_too_large` |
| Tipo de conteúdo não aceito | 415 | `http_415` |
| Validação JSON/query | 422 | `validation_error` |
| Limite de requisições excedido | 429 | `rate_limited` |
| Erro interno ou resposta inválida | 500 | `internal_error` |
| Dependência da operação indisponível | 503 | `http_503` |
| Limitador indisponível | 503 | `temporarily_unavailable` |

As respostas processadas pelo middleware incluem `Cache-Control: no-store`. Headers de protocolo são preservados, como `WWW-Authenticate`, `Allow` e `Retry-After`. O envelope é da aplicação: uma rejeição anterior às rotas, pelo gateway, validação do host ou CORS, pode usar a resposta própria dessa camada.

## Paginação das listagens

O contrato reutilizável está em [`views/pagination.py`](../src/prontuario_backend/views/pagination.py) e já é usado pelas listagens de Unidades, Contextos assistenciais e Medicamentos. Os endpoints de identidade/saúde retornam objetos individuais.

| Parâmetro de query | Regra |
| --- | --- |
| `limit` | Padrão 20; mínimo 1 e máximo 100 |
| `offset` | Padrão 0; mínimo 0 e máximo 100.000 |

Valores fora dos limites recebem 422. A quantidade por página e o teto de offset limitam o custo das consultas; pesquisas muito profundas devem ser reduzidas por filtros do fluxo. Novos filtros devem ser declarados no DTO de query da listagem, que pode estender `PaginationParams`; parâmetros desconhecidos não são ignorados.

Use `Annotated[PaginationParams, Query()]` na entrada e `PageResponse[ItemResponse]` como `response_model`. `ItemResponse` deve ser a View dos campos públicos do recurso, não um dicionário livre nem uma entidade ORM. O parâmetro de tipo indica quais campos cada item pode conter.

O JSON paginado contém:

```json
{"items": [], "total": 0, "limit": 20, "offset": 0}
```

`total` é a contagem após os **mesmos filtros e autorizações** de `items`, antes de aplicar limit/offset. O Controller encaminha os parâmetros validados ao Model; o Model recebe valores simples, aplica autorização/filtros, ordenação e paginação, sem importar Views. Utilize uma ordenação fixa para o fluxo, com chave única de desempate, e uma leitura consistente entre contagem e itens.

Não calcule `total` sobre dados de outros usuários ou organizações. Página vazia, inclusive com offset além do total, é sucesso 200 com `items=[]`. O contrato recusa total negativo, mais itens que o limite e itens posicionados além do total informado.

## Catálogos

Os cinco catálogos ficam disponíveis em desenvolvimento e testes. A integração com autenticação e autorização pertence à Prioridade 5. As tabelas abaixo detalham os erros específicos de cada operação. O OpenAPI também documenta `405`, `413`, `429`, `500` e `503` no envelope compartilhado. A resposta `429` inclui `Retry-After` em segundos.

Em todos os catálogos, PATCH requer ao menos um campo. Campos omitidos preservam o valor anterior. Envie `null` somente para limpar campos anuláveis.

### Unidades

| Método e caminho | Entrada | Sucesso | Erros específicos |
| --- | --- | --- | --- |
| `POST /api/v1/unidades` | JSON `codigo` (até 30), `nome` (até 120), `tipo` (até 40); campos extras recusados | 201, objeto criado | 409 código duplicado; 422 entrada inválida |
| `GET /api/v1/unidades` | Query `limit` e `offset` | 200, página de unidades ativas | 422 paginação inválida |
| `GET /api/v1/unidades/{id}` | `id` UUID | 200, objeto consultado | 404 não encontrada; 422 UUID inválido |
| `PATCH /api/v1/unidades/{id}` | JSON parcial com `nome` e/ou `tipo`; campos extras recusados | 200, objeto atualizado | 404 não encontrada; 422 entrada inválida |
| `DELETE /api/v1/unidades/{id}` | `id` UUID | 204, sem corpo; mantém o registro com `ativo=0` | 404 não encontrada; 422 UUID inválido |

Payload de criação de uma unidade fictícia.

```json
{"codigo":"UN-TESTE-01","nome":"Unidade Escola","tipo":"ensino"}
```

O código é único. A listagem conta e retorna somente unidades ativas, ordenadas por `nome, id`. PATCH preserva `id` e `codigo`; como `nome` e `tipo` não são anuláveis no DDL, `null` explícito é recusado.

### Medicamentos

| Método e caminho | Entrada | Sucesso | Erros específicos |
| --- | --- | --- | --- |
| `POST /api/v1/medicamentos` | JSON com `nome` obrigatório (até 160); demais campos opcionais | 201, objeto criado | 422 entrada inválida |
| `GET /api/v1/medicamentos` | Query `limit`, `offset` e `nome` opcional | 200, página de medicamentos ativos | 422 paginação inválida |
| `GET /api/v1/medicamentos/{id}` | `id` UUID | 200, objeto consultado | 404 não encontrado; 422 UUID inválido |
| `PATCH /api/v1/medicamentos/{id}` | JSON parcial com os campos permitidos | 200, objeto atualizado | 404 não encontrado; 422 entrada inválida |
| `DELETE /api/v1/medicamentos/{id}` | `id` UUID | 204, sem corpo; mantém o registro com `ativo=0` | 404 não encontrado; 422 UUID inválido |

O POST aceita `principio_ativo` e `nome_comercial` até 160 caracteres, `forma_farmaceutica` até 80 e `descricao` textual; esses mesmos campos podem ser enviados no PATCH. `nome` não aceita `null` no PATCH, enquanto os campos opcionais podem ser explicitamente limpos com `null`. Campos desconhecidos são recusados. Nomes iguais são permitidos.

Payload de criação de um medicamento fictício.

```json
{"nome":"Medicamento de demonstração","forma_farmaceutica":"comprimido"}
```

A listagem inclui somente registros ativos e usa a ordem `nome, id`. O filtro `nome` busca uma substring literal, inclusive para `%`, `_` e `!`. Mantém os espaços recebidos e usa o mesmo filtro na contagem e nos itens. A [ADR 0011](../../docs/adr/0011-catalogo-medicamentos.md) detalha a decisão.

### Contextos assistenciais

| Método e caminho | Entrada | Sucesso | Erros específicos |
| --- | --- | --- | --- |
| `POST /api/v1/contextos-assistenciais` | JSON `codigo` (até 45), `nome` (até 120), `tipo_atendimento` (até 30) e `nivel_cuidado` opcional (até 50); campos extras recusados | 201, objeto criado | 409 código duplicado; 422 entrada inválida |
| `GET /api/v1/contextos-assistenciais` | Query `limit` e `offset` | 200, página de contextos ativos | 422 paginação inválida |
| `GET /api/v1/contextos-assistenciais/{id}` | `id` UUID | 200, objeto consultado | 404 não encontrado; 422 UUID inválido |
| `PATCH /api/v1/contextos-assistenciais/{id}` | JSON parcial com `nome`, `tipo_atendimento` e/ou `nivel_cuidado`; campos extras recusados | 200, objeto atualizado | 404 não encontrado; 422 entrada inválida |
| `DELETE /api/v1/contextos-assistenciais/{id}` | `id` UUID | 204, sem corpo; mantém o registro com `ativo=0` | 404 não encontrado; 422 UUID inválido |

Payload de criação de um contexto fictício.

```json
{"codigo":"CTX-TESTE-01","nome":"Consulta simulada","tipo_atendimento":"consulta"}
```

O código é único. A listagem conta e retorna somente contextos ativos, ordenados por `nome, id`. PATCH preserva `id` e `codigo`; `nivel_cuidado` aceita `null` explícito para limpar o campo.

### Profissionais

| Método e caminho | Entrada | Sucesso | Erros específicos |
| --- | --- | --- | --- |
| `POST /api/v1/profissionais` | JSON `nome` (até 160) e `categoria` (até 40) obrigatórios; campos de registro opcionais | 201, objeto criado | 422 entrada inválida |
| `GET /api/v1/profissionais` | Query `limit`, `offset`, `nome` e `categoria`; nome e categoria filtram pelo texto informado | 200, página de profissionais ativos | 422 filtro ou paginação inválida |
| `GET /api/v1/profissionais/{id}` | `id` UUID | 200, objeto consultado | 404 não encontrado; 422 UUID inválido |
| `PATCH /api/v1/profissionais/{id}` | JSON parcial com os campos permitidos; campos extras recusados | 200, objeto atualizado | 404 não encontrado; 422 entrada inválida |
| `DELETE /api/v1/profissionais/{id}` | `id` UUID | 204, sem corpo; mantém o registro com `ativo=0` | 404 não encontrado; 422 UUID inválido |

O cadastro aceita `conselho` até 30 caracteres, `numero_registro` até 50 e `uf_registro` com duas letras. Esses campos são opcionais e aceitam `null`. A UF é validada conforme as siglas dos estados brasileiros e normalizada para maiúsculas.

Payload de criação de um profissional fictício.

```json
{
  "nome": "Profissional Simulado",
  "categoria": "enfermagem",
  "conselho": "COREN",
  "numero_registro": "123456",
  "uf_registro": "rs"
}
```

A resposta contém `id` como UUID, `nome`, `categoria`, `conselho`, `numero_registro`, `uf_registro`, `ativo` e `criado_em`. Os campos de registro podem ser `null`.

A listagem inclui somente profissionais ativos e ordena por `nome, id`. A contagem utiliza o mesmo critério da listagem. PATCH preserva os campos omitidos, exige ao menos um campo e não permite `null` em `nome` ou `categoria`. Os campos de registro aceitam `null` explícito para limpar seus valores. Nomes iguais são permitidos.

## Leitos

As rotas abaixo são habilitadas em desenvolvimento e testes. Não exigem autenticação nesta etapa; a integração com a autenticação pertence à Prioridade 5.

| Método e caminho | Entrada | Sucesso | Respostas de erro documentadas |
| --- | --- | --- | --- |
| `POST /api/v1/unidades/{unidade_id}/leitos` | JSON `codigo` (até 30); campos extras recusados | 201, objeto criado | 404 unidade não encontrada; 409 código duplicado na unidade; 422 entrada inválida |
| `GET /api/v1/unidades/{unidade_id}/leitos` | Query `limit` e `offset` | 200, página da unidade | 404 unidade não encontrada; 422 paginação inválida |
| `GET /api/v1/leitos/{id}` | `id` UUID | 200, objeto consultado | 404 leito não encontrado; 422 UUID inválido |
| `PATCH /api/v1/leitos/{id}` | JSON parcial com `codigo`; campos extras recusados | 200, objeto atualizado | 404 leito não encontrado; 409 código duplicado na unidade; 422 entrada inválida |

Exemplo de criação:

```json
{"codigo":"LEITO-01"}
```

O código é único apenas dentro da unidade. A listagem usa os mesmos filtros para contagem e itens, ordena por `codigo, id` e não altera a situação do leito. PATCH preserva `id`, `unidade_id` e `situacao`.

## Turmas

| Método e caminho | Entrada | Sucesso | Erros específicos |
| --- | --- | --- | --- |
| `POST /api/v1/turmas` | JSON `codigo` (até 50), `nome` (até 120), `professor_id` UUID e `periodo` opcional (até 40); campos extras recusados | 201, turma criada com `status=ativa` | 404 professor inexistente; 409 código duplicado; 422 entrada inválida |
| `GET /api/v1/turmas` | Query `limit`, `offset` e `professor_id` UUID opcional | 200, página de turmas | 422 filtro ou paginação inválida |
| `GET /api/v1/turmas/{id}` | `id` UUID | 200, turma consultada | 404 não encontrada; 422 UUID inválido |
| `PATCH /api/v1/turmas/{id}` | JSON parcial com `nome` e/ou `periodo`; campos extras recusados | 200, turma atualizada | 404 não encontrada; 422 entrada inválida |
| `POST /api/v1/turmas/{id}/encerramento` | `id` UUID | 200, turma atualizada com `status=encerrada` | 404 não encontrada; 422 UUID inválido |

Payload fictício de criação:

```json
{"codigo":"TURMA-01","nome":"Turma simulada","professor_id":"fcf58226-0d94-4ba3-9b82-074890cc648e","periodo":"2026.1"}
```

O filtro por professor é aplicado tanto à contagem quanto aos itens. A listagem usa a ordenação fixa `nome, id`; páginas vazias retornam 200. PATCH preserva código e professor; `periodo` pode ser enviado como `null` para limpar o valor. Encerrar é idempotente e não remove dados.

## Atendimentos

As rotas de atendimentos estão disponíveis somente em desenvolvimento e testes. A integração com autenticação e autorização existente fica para a Prioridade 5. Para criar episódios, configure `ATENDIMENTO_TEST_AUTHOR_ID` com o UUID de um usuário local ativo já existente no banco selecionado. A API não cria nem reativa esse usuário, e o cliente não pode informar autoria no JSON. Sem uma identidade local válida, o POST retorna 503.

| Método e caminho | Entrada | Sucesso | Erros específicos |
| --- | --- | --- | --- |
| `POST /api/v1/pacientes/{paciente_id}/atendimentos` | UUID do paciente na URL; JSON com `unidade_id`, `tipo_atendimento` (1–30) e `admissao_em` ISO 8601 com fuso | 201, episódio criado | 404 paciente/unidade inexistentes ou fora do escopo fictício; 422 entrada inválida; 503 identidade local não configurada |
| `GET /api/v1/pacientes/{paciente_id}/atendimentos` | Query `limit`, `offset`, `tipo_atendimento` e `status` opcionais | 200, página de episódios fictícios | 404 paciente inexistente ou fora do escopo fictício; 422 query inválida |
| `GET /api/v1/atendimentos/{id}` | `id` UUID | 200, episódio consultado | 404 não encontrado ou fora do escopo fictício; 422 UUID inválido |
| `PATCH /api/v1/atendimentos/{id}` | JSON com `diagnostico_resumo` textual ou `null`; campos extras recusados | 200, episódio atualizado | 404 não encontrado ou fora do escopo fictício; 422 entrada inválida |

O POST normaliza a admissão para UTC antes de gravar em `DATETIME(6)`; as respostas representam o horário com fuso UTC. A listagem ordena por admissão decrescente e usa os mesmos filtros na contagem e nos itens. Uma página vazia para paciente fictício existente retorna 200. GET e PATCH por ID não expõem nem alteram episódios vinculados a pacientes não fictícios. PATCH aceita `null` para limpar o resumo, mas não aceita corpo vazio nem outras propriedades.

Exemplo de criação:

```json
{
  "unidade_id": "fcf58226-0d94-4ba3-9b82-074890cc648e",
  "tipo_atendimento": "consulta",
  "admissao_em": "2026-11-18T09:00:00-03:00"
}
```

## Sinais vitais

As rotas de sinais vitais ficam disponíveis somente em desenvolvimento e testes. A
integração com autenticação e autorização pertence à Prioridade 5. O POST usa
`ATENDIMENTO_TEST_AUTHOR_ID` como identidade local; a configuração deve apontar
para um usuário ativo já existente no banco selecionado. Sem essa identidade, o
POST responde **503**. O cliente não pode enviar autoria no corpo.

| Método e caminho | Entrada | Sucesso | Erros específicos |
| --- | --- | --- | --- |
| `POST /api/v1/atendimentos/{atendimento_id}/sinais-vitais` | UUID do atendimento e JSON com `medido_em` obrigatório | 201, aferição criada | 404 atendimento inexistente ou fora do escopo fictício; 422 entrada inválida; 503 autoria local não configurada |
| `GET /api/v1/atendimentos/{atendimento_id}/sinais-vitais` | Query `limit`, `offset`, `medido_desde` e `medido_ate` | 200, página de aferições | 404 atendimento inexistente ou fora do escopo fictício; 422 query inválida |
| `GET /api/v1/sinais-vitais/{id}` | `id` UUID | 200, aferição consultada | 404 não encontrada; 422 UUID inválido |

`medido_em`, `medido_desde` e `medido_ate` usam ISO 8601 com fuso. O período é
inclusive; `medido_desde` não pode ser posterior a `medido_ate`. A listagem
ordena por `medido_em` decrescente e `id`, usa os mesmos filtros na contagem e
nos itens e aplica `limit`/`offset` depois deles.

As medidas opcionais são `pas`, `pad`, `fc`, `fr`, `temperatura`, `spo2`,
`glicemia`, `diurese`, `peso`, `altura` e `dor_num`; `observacoes` é texto
opcional. Os decimais respeitam as precisões/escalas do DDL (`7,2`, `5,2`,
`8,2` ou `12,2`) e são representados como strings JSON com exatamente duas casas
decimais em POST e GET. `dor_num` é inteiro entre 0 e 10; `spo2` fica entre 0 e
100; `peso` e `altura` devem ser maiores que zero. Campos desconhecidos são
recusados.

Exemplo fictício de criação:

```json
{
  "medido_em": "2026-11-18T09:30:00-03:00",
  "observacoes": "Aferição de simulação"
}
```

## Agendamentos fictícios

| Método e caminho | Entrada | Sucesso | Erros específicos |
| --- | --- | --- | --- |
| `POST /api/v1/agendamentos` | JSON com `paciente_id`, `unidade_id`, `inicio_previsto_em` e `fim_previsto_em` opcional; campos extras recusados | 201, agendamento com `status=agendado` e `atendimento_id=null` | 404 paciente fictício ativo ou unidade ativa não encontrado; 422 entrada inválida |
| `GET /api/v1/agendamentos` | Query `limit`, `offset`, `paciente_id`, `unidade_id`, `status`, `inicio_previsto_de/ate` e `fim_previsto_de/ate` opcionais | 200, página de agendamentos | 422 filtro ou paginação inválida |
| `GET /api/v1/agendamentos/{id}` | `id` UUID | 200, agendamento consultado | 404 não encontrado; 422 UUID inválido |
| `PATCH /api/v1/agendamentos/{id}` | JSON parcial com `inicio_previsto_em` e/ou `fim_previsto_em`; campos extras recusados | 200, agendamento reagendado | 404 não encontrado; 409 status diferente de `agendado`; 422 entrada ou intervalo inválido |
| `POST /api/v1/agendamentos/{id}/cancelamento` | `id` UUID | 200, agendamento com `status=cancelado` | 404 não encontrado; 409 status diferente de `agendado`; 422 UUID inválido |

Payload fictício de criação:

```json
{"paciente_id":"00000000-0000-0000-0000-000000000101","unidade_id":"00000000-0000-0000-0000-000000000301","inicio_previsto_em":"2026-12-11T14:00:00Z","fim_previsto_em":"2026-12-11T14:30:00Z"}
```

O paciente deve ser ativo e fictício, e a unidade deve estar ativa. A listagem usa a ordem fixa `inicio_previsto_em, id`. `fim_previsto_em` pode ser omitido ou enviado como `null`; quando informado, deve ser posterior ao início. Reagendar ou cancelar um registro com status diferente de `agendado` retorna 409. O cancelamento preserva o registro. Esta área fica habilitada somente em desenvolvimento e testes; a integração com autenticação pertence à etapa seguinte.

## Pacientes fictícios

As rotas estão disponíveis em desenvolvimento e testes.

| Método | Caminho | Resposta |
| --- | --- | --- |
| POST | `/api/v1/pacientes` | 201 |
| GET | `/api/v1/pacientes` | 200, página de pacientes ativos |
| GET | `/api/v1/pacientes/{id}` | 200 |
| PATCH | `/api/v1/pacientes/{id}` | 200 |
| DELETE | `/api/v1/pacientes/{id}` | 204, sem corpo |

Exemplo de cadastro:

```json
{"identificador":"PAC-TESTE-01","nome":"Paciente Simulado","nascimento":"2000-01-15"}
```

O identificador é único (409 quando duplicado). IDs ausentes retornam 404 e
entradas inválidas retornam 422. Em PATCH, campos omitidos são preservados.
`nascimento` e `sexo` podem ser limpos com `null`. DELETE desativa o registro,
retirando-o das listagens, e o backend fixa `ficticio=1` na criação.

## Testes e acompanhamento

Os testes unitários verificam os DTOs e os limites. Os testes de contrato usam requisições HTTP reais contra a aplicação em memória, e cobrem os schemas gerados, as respostas documentadas e a validação HTTP. A geração do OpenAPI é verificada sem acesso ao banco. A regressão do login é validada separadamente com MySQL descartável. Evidências e autorizações estão na [etapa 3 do F01](../../docs/historico/F01.md).

## Grupos de trabalho

Disponível em desenvolvimento e testes. POST de grupo recebe `{"nome":"Grupo de simulação A"}`.
A identidade local de autoria é obrigatória. POST de membro recebe `aluno_id` como UUID.

| Método | Caminho | Resposta |
| --- | --- | --- |
| POST | `/api/v1/turmas/{turma_id}/grupos` | 201 |
| GET | `/api/v1/turmas/{turma_id}/grupos` | 200, página |
| GET | `/api/v1/grupos/{id}` | 200 |
| PATCH | `/api/v1/grupos/{id}` | 200 |
| POST | `/api/v1/grupos/{id}/encerramento` | 200 |
| GET | `/api/v1/grupos/{grupo_id}/membros` | 200, página |
| POST | `/api/v1/grupos/{grupo_id}/membros` | 201 |
| DELETE | `/api/v1/grupos/{grupo_id}/membros/{membro_id}` | 204 |

PATCH aceita somente `nome`. Recursos ausentes retornam 404, entradas inválidas
retornam 422 e vínculos incompatíveis retornam 409. O encerramento do vínculo
preserva seu histórico. A autoria indisponível retorna 503.

# ProntuárioEdu para Web

Frontend educacional em Django 5.2 LTS, com templates renderizados no servidor e CSS próprio. A interface usa HTTP e os [contratos públicos](../contracts/README.md) do FastAPI. O Django não precisa de banco próprio.

## Ver os dados de exemplo

Na raiz do repositório, com Docker Compose 2.24.4 ou posterior, execute um único comando para iniciar ou atualizar a demo.

```bash
docker compose -f web/compose.demo.yaml up --build --wait
```

O Compose constrói a imagem local `prontuario-web:demo`, ativa `WEB_DEMO=1` e aguarda uma resposta do Django. Repetir o comando atualiza o mesmo serviço. Executar também `docker run` cria outro contêiner e pode causar conflito de porta.

Abra [a demonstração](http://127.0.0.1:3001) na máquina que executa o Docker. A Emergência mostra três pacientes fictícios. Os exemplos de [demo.py](src/portal/demo.py) ficam em memória e dispensam a API e o banco.

**No Codex Cloud**, abra **+ → Desktop** no painel lateral e acesse `http://127.0.0.1:3001` no Chrome compartilhado. O `localhost` do seu computador só alcança o serviço remoto com encaminhamento de porta.

### Porta ocupada ou página em branco

Confira o estado do serviço e a porta publicada pelo Docker para a porta interna 3000.

```bash
docker compose -f web/compose.demo.yaml ps
docker compose -f web/compose.demo.yaml port web 3000
```

Se outro serviço ocupar a porta 3001, crie ou edite o arquivo `web/.env` com a linha abaixo e repita o comando de inicialização.

```dotenv
WEB_DEMO_PORT=3002
```

Abra `http://127.0.0.1:3002` somente quando o Compose indicar essa porta. Se o serviço falhar, consulte `docker compose -f web/compose.demo.yaml logs web`.

Para parar a demo e liberar a porta, execute

```bash
docker compose -f web/compose.demo.yaml down
```

## Subir com o backend isolado

Na raiz do repositório, com Docker Compose 2.24.4 ou posterior:

```bash
docker compose -p prontuario-web -f backend/compose.test.yaml -f backend/compose.web.yaml up --build --wait
```

Acesse [localhost:3000](http://localhost:3000). Somente o frontend é publicado para navegação, em loopback. O Django chama `http://backend:8000` na rede interna. O MySQL reutiliza a configuração descartável do Compose de teste em volume próprio do projeto Compose. Se a porta 3307 estiver ocupada, escolha outra com `MYSQL_TEST_PORT`. Use esse stack apenas com registros fictícios.

A interface consulta unidades e leitos, pacientes, atendimentos e aferições. A lista da unidade no modo API mostra leitos. O contrato atual de pacientes não oferece filtro por unidade ou associação ao leito, então a consulta de pacientes fica na seção própria. O formulário de sinais vitais usa as medidas e a escala numérica aceitas pela API. Para registrar, defina `ATENDIMENTO_TEST_AUTHOR_ID` com o UUID de um usuário ativo já existente no banco isolado e recrie o serviço. Os endpoints clínicos atuais pertencem aos ambientes de desenvolvimento e teste.

No modo API, a lista começa vazia quando o banco do ambiente ainda não tem pacientes. Os exemplos aparecem apenas no modo demonstração.

## Referência visual

[modulos-prontuario-edu](https://www.canva.com/design/DAHbNvpmkdA) orienta o painel de unidades e pacientes, o cabeçalho de atendimento e a tela de sinais vitais. Os ícones em `src/portal/static/portal/canva/` foram extraídos como caminhos vetoriais do PDF fornecido. As fontes locais Inter, Poppins e Nunito Sans têm suas licenças em `src/portal/static/portal/fonts/`.

Emergência, Internação e UTI exibem os módulos assistenciais comuns dentro de um atendimento. A Maternidade acrescenta Parto Seguro, Apgar/Capurro e Triagem Neonatal. O Centro cirúrgico acrescenta Cirurgia Segura. A CME exibe Rastreio de Kits, Área Suja, Estoque e Esterilização sem carregar dados clínicos.

Sinais Vitais fica acessível a partir de um atendimento. Os módulos sem contrato HTTP aparecem indisponíveis. A tela mostra a referência visual de Glasgow sem enviar esses campos. O IMC é calculado localmente a partir de peso em kg e altura em cm e fica fora da requisição.

# ProntuárioEdu para Web

Frontend educacional em Django 5.2 LTS, com templates renderizados no servidor e CSS próprio. A interface usa HTTP e os [contratos públicos](../contracts/README.md) do FastAPI. O Django não precisa de banco próprio.

## Subir com o backend isolado

Na raiz do repositório, com Docker Compose 2.24.4 ou posterior:

```bash
docker compose -p prontuario-web -f backend/compose.test.yaml -f backend/compose.web.yaml up --build --wait
```

Acesse [localhost:3000](http://localhost:3000). Somente o frontend é publicado para navegação, em loopback. O Django chama `http://backend:8000` na rede interna. O MySQL reutiliza a configuração descartável do Compose de teste em volume próprio do projeto Compose. Se a porta 3307 estiver ocupada, escolha outra com `MYSQL_TEST_PORT`. Use esse stack apenas com registros fictícios.

A interface consulta unidades e leitos, pacientes, atendimentos e aferições. A lista da unidade no modo API mostra leitos. O contrato atual de pacientes não oferece filtro por unidade ou associação ao leito, então a consulta de pacientes fica na seção própria. O formulário de sinais vitais usa as medidas e a escala numérica aceitas pela API. Para registrar, defina `ATENDIMENTO_TEST_AUTHOR_ID` com o UUID de um usuário ativo já existente no banco isolado e recrie o serviço. Os endpoints clínicos atuais pertencem aos ambientes de desenvolvimento e teste.

## Ver os dados de exemplo

Na raiz do repositório:

```bash
docker compose -f web/compose.demo.yaml up --build -d
```

Abra [localhost:3001](http://localhost:3001). A página identifica os dados fictícios e abre na Emergência. Os exemplos sintéticos de pacientes, leitos, atendimentos e aferição vêm de `src/portal/demo.py` e existem apenas em memória no modo de demonstração. A demonstração funciona sem o backend e pode rodar junto com o modo API da porta 3000.

Se já tiver a imagem `prontuario-web:demo`, pode reaproveitá-la em vez do Compose:

```bash
docker run --rm -p 127.0.0.1:3001:3000 -e WEB_DEMO=1 prontuario-web:demo
```

No mapeamento acima, `3001` é a porta no seu computador e `3000` é a porta dentro do container. Se a 3001 também estiver ocupada, escolha outra porta local. Com Compose, use por exemplo `WEB_DEMO_PORT=3002 docker compose -f web/compose.demo.yaml up --build -d` e abra a porta 3002.

No modo API, a lista começa vazia quando o banco do ambiente ainda não tem pacientes. Os exemplos aparecem apenas no modo demonstração.

## Referência visual

[modulos-prontuario-edu](https://www.canva.com/design/DAHbNvpmkdA) orienta o painel de unidades e pacientes, o cabeçalho de atendimento e a tela de sinais vitais. Os ícones em `src/portal/static/portal/canva/` foram extraídos como caminhos vetoriais do PDF fornecido. As fontes locais Inter, Poppins e Nunito Sans têm suas licenças em `src/portal/static/portal/fonts/`.

Emergência, Internação e UTI exibem os módulos assistenciais comuns dentro de um atendimento. A Maternidade acrescenta Parto Seguro, Apgar/Capurro e Triagem Neonatal. O Centro cirúrgico acrescenta Cirurgia Segura. A CME exibe Rastreio de Kits, Área Suja, Estoque e Esterilização sem carregar dados clínicos.

Sinais Vitais fica acessível a partir de um atendimento. Os módulos sem contrato HTTP aparecem indisponíveis. A tela mostra a referência visual de Glasgow sem enviar esses campos. O IMC é calculado localmente a partir de peso em kg e altura em cm e fica fora da requisição.

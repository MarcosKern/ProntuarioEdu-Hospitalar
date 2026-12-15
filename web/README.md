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

```bash
docker build -t prontuario-web:demo web
docker run --rm -p 127.0.0.1:3000:3000 -e WEB_DEMO=1 prontuario-web:demo
```

O modo demonstração é uma consulta de exemplos sintéticos, com unidades, pacientes, leitos ilustrativos, atendimentos e uma aferição. Ele abre na Emergência e funciona sozinho. Os exemplos ficam em `src/portal/demo.py` e nenhuma gravação é habilitada nesse modo. Para ver a API real, suba o stack da seção anterior depois de parar esse contêiner.

## Referência visual

[modulos-prontuario-edu](https://www.canva.com/design/DAHbNvpmkdA) orienta o painel de unidades e pacientes, o cabeçalho de atendimento e o formulário de sinais vitais. Os módulos do protótipo que ainda carecem de contratos aparecem indisponíveis. Glasgow, escalas de dor alternativas e IMC ficam fora do cadastro atual.

Os componentes referenciam os IDs de mídia do Canva e aplicam as cores do design. Para usar os originais, exporte os ícones como PNG transparente e salve cada um em `src/portal/static/portal/canva/<ID>.png`. O conjunto original não pôde ser baixado neste ambiente. Até a inclusão dos PNGs, a UI mostra símbolos locais como substitutos. Os IDs estão em `src/portal/views.py`.

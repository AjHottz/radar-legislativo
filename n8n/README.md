# Automação n8n - Radar Legislativo (Onda 5)

Este diretório contém o fluxo exportado [radar_legislativo_workflow.json](./radar_legislativo_workflow.json) pronto para importação no **n8n** (execução local via `npx n8n`, Docker ou n8n Cloud).

## Antes de Rodar: Campos Sanitizados

A cópia versionada não carrega destinatários reais nem identificadores de conversa. Após importar, preencha os dois campos abaixo com os seus valores:

| Nó | Campo | Valor no repositório | O que preencher |
|---|---|---|---|
| `Enviar relatorio diario Brevo` e `Enviar relatorio semanal Brevo` | `sender` | `remetente@seudominio.com` | O endereço remetente verificado na sua conta Brevo |
| `Enviar relatorio diario Brevo` e `Enviar relatorio semanal Brevo` | `recipients` | `destinatario1@exemplo.com; destinatario2@exemplo.com` | E-mails separados por `;` |
| `Enviar alerta diario Telegram` e `Enviar resumo semanal Telegram` | `chatId` | `SEU_CHAT_ID_TELEGRAM` | O id numérico do seu chat ou grupo |

Esses três campos são de ambiente, não de código: mudam conforme quem roda o fluxo, e por isso nenhum deles carrega valor real na cópia versionada. Endereço de e-mail em repositório público é colhido por robô de spam, e o `chatId` identifica uma conversa privada.

As credenciais (Postgres, Telegram API e Brevo) são referenciadas por nome e ficam no cofre da própria instância n8n: nenhum segredo trafega neste arquivo.

> **Por que não no `.env` do projeto.** O `.env` da raiz é lido por `src/config.py`, ou seja, pelo pipeline Python. Os nós Brevo e Telegram executam dentro do n8n, que não enxerga esse arquivo. O valor real vive no cofre e nos parâmetros da própria instância, e o script de sincronização do repositório para a instância preserva os três campos em vez de sobrescrevê-los com os marcadores.

## Fluxos Incluídos no JSON

1. **Ingestão Diária + Alerta Crítico (06h00 BRT):**
   - `Agendar pipeline diario 06h` -> dispara diariamente às 06:00 (`America/Sao_Paulo`).
   - `Executar pipeline Python (8085)` -> envia `POST http://127.0.0.1:8085/run-pipeline` para [webhook_runner.py](../src/webhook_runner.py) (`days=2`, `limit=1000`, sem retry para nao duplicar pipeline).
   - `Consultar proposicoes do dia util` -> aplica a **regra única de seleção** (ver o quadro no fim desta seção), com duas travas que vieram da observação do alerta em produção:
     - **Janela do dia útil anterior, pela CTE `janela_dia`.** Primeiro o alerta usava 24h e saía vazio toda segunda, porque a Câmara não senta no fim de semana. A correção seguinte foi para 72h rolantes, o que resolveu a segunda mas fez a mesma proposição reaparecer em até três alertas consecutivos. A versão atual recorta o dia útil anterior fechado, recuando três dias na segunda (para alcançar a sexta e varrer junto o fim de semana) e dois no domingo. Medido sobre 21 dias corridos da base, o pool do alerta ficou entre 11 e 109 proposições, folgado para o `LIMIT 10`.
     - **Nada de esticar a janela quando não há atividade.** Uma versão intermediária recuava o início até o último dia que tivesse proposição, para nunca mandar boletim vazio. Isso reintroduzia o defeito original em escala menor: durante o recesso parlamentar o início ficaria congelado no último dia útil e o boletim repetiria as mesmas proposições todo dia por semanas. Feriado, ponte e recesso agora produzem janela vazia mesmo: o alerta do Telegram simplesmente não dispara (sem itens, os nós seguintes não executam) e o e-mail troca a seção de proposições por um aviso explícito.
     - **Exclui trâmite, em duas camadas.** A primeira é estrutural e corta por `sigla_tipo`, deixando passar só matéria legislativa de fato (`PL`, `PLP`, `PEC`, `MPV`, `PDL`, `PDC`, `PLV`). Parecer (`PAR`), substitutivo (`SBT`, `SBT-A`), relatório (`PRL`), requerimento (`REQ`, `RIC`), indicação (`INC`) e emenda (`EMC`, `EMP`, `EMR`) são trâmite interno de comissão. A segunda é textual e descarta resumo em que o modelo avisa que a ementa não descreve o mérito.
     - **Por que a camada textual não basta sozinha.** Ela foi a primeira tentativa e vaza, porque depende da redação do modelo, que varia: pega "puramente procedimental" mas deixa passar "estritamente procedimental". Medido na base, escapavam `92%` dos `SBT`, `97%` dos `INC`, `84%` dos `RIC` e `81%` dos `EMC`. Na prática, metade do alerta diário saía como `PAR 1/0` e `SBT-A 1/0`, que nem número útil têm (pareceres chegam da API com `numero = 1` e `ano = 0`). A sigla vem estruturada da API e não depende de texto gerado, então o corte por tipo resolve de vez. O pool sobrevive com folga: medido em 14 dias úteis, ficou entre `17` e `82` itens para um `LIMIT` de `10`.
   - `Enviar somente em dia util` -> nó `IF` com `{{ $now.weekday }} <= 5` (Luxon: 1 é segunda, 7 é domingo, no fuso `America/Sao_Paulo` do workflow). **Por que ele existe:** mesmo com a janela do dia útil anterior, sem o gate o sábado mandaria a sexta, o domingo mandaria sexta e sábado, e a segunda mandaria os três, ou seja, a sexta sairia em três boletins seguidos. O gatilho continua diário de propósito, para que a ingestão não perca o que a Câmara protocola na sexta à tarde; apenas o envio é barrado. A saída falsa não leva a lugar nenhum.
   - `Agregar alertas criticos` + `Enviar alerta diario Telegram` -> consolida em HTML e envia o alerta no Telegram quando há correspondência.
   - `Consultar dados relatorio diario` -> monta o payload do boletim executivo (KPIs, termômetro temático, proposições prioritárias, votações e despesas da cota). O `top_props` usa a mesma CTE `janela_dia` do alerta. **Esta consulta não tinha filtro de data nenhum:** ordenava as 11.664 proposições da base inteira por similaridade e cortava as 6 primeiras, de modo que o boletim "diário" repetia as mesmas 6 proposições todo dia. Era diário apenas no horário de disparo.
     - **As despesas recortam por `data_documento`, não por `ano`/`mes`.** A primeira correção filtrou a cota pela competência (`ano` e `mes`), o que não separa nada: a janela diária (`11/12` a `14/12`) e a semanal (`06/12` a `12/12`) caem no mesmo mês, então os dois boletins traziam o mesmo número. `data_documento` é `DATE` e está preenchida em `98,5%` das linhas, então é ela que tem a granularidade do recorte. Regra geral: o filtro precisa ter granularidade igual ou menor que a menor janela que se queira distinguir.
     - **O zero do diário é verdadeiro, e a seção mostra período e mês lado a lado.** A CEAP é publicada com defasagem de dias (`MAX(data_documento)` era `10/12` com o pipeline rodando em `14/12`), então a janela diária costuma somar `R$ 0,00`. Esticar a janela até achar conteúdo recriaria o defeito já descrito acima, então o boletim publica o zero junto com `ultima_data_despesa`, que diz até quando a Câmara publicou. **O cartão do topo fica só com o acumulado** (`R$ 44,24 mi` em `512` deputados), porque é estreito e empilhar quatro valores ali quebrava o número em várias linhas. **O detalhe vive na seção 4**, que tem largura: quatro cartões, dois do recorte do período e dois do mês calendário, cada um com o seu total no cabeçalho. Medido em `14/12`: `dia útil 11/12 a 13/12` (`R$ 0,00`), `semana 06/12 a 12/12` (`R$ 214.045,74`) e `mês 12/2026` (`R$ 1,59 mi`). **Recorte sem lançamento vira aviso dentro do cartão**, não caixa vazia: antes a seção do boletim diário saía com dois quadros em branco, porque as tabelas simplesmente não tinham linha. As CTEs `janela_dia` e `janela_semana` existem nas duas consultas, mesmo que cada edição use só a sua para recortar proposições. O mês usa a mesma `data_documento` do período, de propósito: os três números encaixam (`período ≤ mês ≤ acumulado`), o que não aconteceria misturando competência e data de documento, já que dezembro soma `R$ 713 mil` por competência e `R$ 1,59 mi` por data de documento (a diferença são reembolsos protocolados em dezembro referentes a meses anteriores).
     - **O termômetro temático traz acumulado e período na mesma linha.** As duas colunas saem de uma única agregação com `FILTER`, e não de duas CTEs: separadas, elas divergiriam sempre que um tema entrasse no top 8 de uma e ficasse de fora da outra. A ordenação segue o período, então o ranking do diário difere do semanal, que é o comportamento desejado.
   - `Gerar HTML relatorio diario` + `Enviar relatorio diario Brevo` -> renderiza o HTML e envia por e-mail. Com a janela fechada o período pode legitimamente não ter proposição alguma, então a seção de proposições prioritárias cai para um aviso explícito de que a Câmara não registrou atividade no período, em vez de sair com o cabeçalho órfão.

2. **Digest Semanal Executivo (Segunda-feira 08h00 BRT):**
   - `Agendar resumo semanal Seg 08h` -> dispara semanalmente às segundas-feiras às 08:00 (`America/Sao_Paulo`).
   - `Consultar Top 5 semanal (semana anterior)` -> aplica a mesma regra única, recortando a última semana completa de **domingo a sábado** pela CTE `janela_semana`. Antes eram 7 dias rolantes contados do instante do disparo, que invadiam a própria segunda de manhã. Rodando na segunda `14/12`, a janela é `06/12` a `12/12`. A ordenação prioriza matéria substantiva (`PL`, `PLP`, `PEC`, `MPV`) antes da similaridade temática, para que o boletim não seja tomado por parecer, substitutivo e requerimento de documento, que são trâmite interno.
   - `Agregar Top 5 semanal` + `Enviar resumo semanal Telegram` -> consolida o Top 5 em HTML e envia o boletim no Telegram.
   - `Consultar dados relatorio semanal` + `Gerar HTML relatorio semanal` + `Enviar relatorio semanal Brevo` -> mesmo boletim executivo do diário, com o `top_props` recortado pela CTE `janela_semana`. Os KPIs de contexto do painel (`proposicoes_7d`, `votacoes_7d`) seguem como janela rolante de 7 dias de propósito: são indicadores de volume recente, não a seleção editorial do boletim.

> **A regra única de seleção.** Os quatro nós de consulta (alerta e boletim, diário e semanal) usam exatamente o mesmo `WHERE` e o mesmo `ORDER BY`, variando só a janela e o `LIMIT`. Telegram e e-mail da mesma periodicidade entregam a mesma lista, na mesma ordem:
>
> ```sql
> WHERE tema_ia IS NOT NULL
>   AND resumo_executivo IS NOT NULL
>   AND sigla_tipo IN ('PL', 'PLP', 'PEC', 'MPV', 'PDL', 'PDC', 'PLV')
>   AND resumo_executivo NOT ILIKE '%sem m_rito detalhado%'
>   AND resumo_executivo NOT ILIKE '%puramente procedimental%'
>   AND resumo_executivo NOT ILIKE '%mero tr_mite%'
>   AND resumo_executivo NOT ILIKE '%tramita__o/parecer%'
>   AND <janela_dia | janela_semana>
> ORDER BY <os 3 temas monitorados primeiro>
>   , <PL/PLP/PEC/MPV antes de PDL/PDC/PLV>
>   , similaridade_tema DESC NULLS LAST
> LIMIT <10 no diario | 5 no semanal>
> ```
>
> Antes disso cada canal selecionava à sua maneira: o alerta restringia a 4 temas e filtrava mérito, o boletim abria todos os temas e não filtrava nada, e as ordenações divergiam em quase todos os nós. O mesmo dia podia render listas diferentes no Telegram e no e-mail.

> **As duas janelas do workflow.** `janela_dia` recorta o dia útil anterior fechado e serve ao alerta e ao boletim diário. `janela_semana` recorta a última semana completa de domingo a sábado e serve ao Top 5 e ao boletim semanal. As duas comparam `data_apresentacao` (timestamptz) contra o limite convertido de data de São Paulo, e não a data truncada da coluna, para que o índice `idx_fato_proposicoes_data` continue sendo usado. O recorte é sempre pela data de apresentação, nunca pela de processamento: um reprocessamento em lote da base antiga não pode virar alerta.

## Execução Local sem Docker (`npx n8n` + HTTP Runner)

Como o ambiente conta com Node.js, você pode subir tudo localmente em dois terminais:

1. **Terminal 1 (Runner Python do Pipeline):**
   ```powershell
   .\.venv\Scripts\python.exe -m src.webhook_runner
   ```
   *(Endpoint ativo em `http://127.0.0.1:8085`: `GET /health` e `POST /run-pipeline`.)*

2. **Terminal 2 (n8n local via npx, priorizando IPv4 no Windows):**
   ```powershell
   $env:N8N_PORT="5678"
   $env:GENERIC_TIMEZONE="America/Sao_Paulo"
   $env:NODE_OPTIONS="--dns-result-order=ipv4first"
   npx -y n8n start
   ```
   > **A flag `NODE_OPTIONS` não é opcional.** `api.telegram.org` publica registro `AAAA` (IPv6) e `A` (IPv4). Em rede sem rota IPv6 externa, o Node tenta primeiro o IPv6 e fica pendurado até estourar, e o nó falha com `The connection timed out`. Medido nesta máquina: IPv6 expira, IPv4 conecta em `0,19s`.
   >
   > Se o n8n subir sem essa variável, os envios ao Telegram falham de forma intermitente mesmo com `Retry on Fail` ligado, porque cada retentativa repete a tentativa IPv6. Para conferir se a instância em execução está correta:
   >
   > ```powershell
   > python -c "import socket; print(socket.getaddrinfo('api.telegram.org', 443, socket.AF_INET)[0][4])"
   > ```
   >
   > O mesmo vale para o Postgres: use o Session Pooler IPv4 (`aws-0-sa-east-1.pooler.supabase.com:5432`), não o host direto.
   Acesse `http://localhost:5678`, vá em **Workflows -> Import from File** e selecione `n8n/radar_legislativo_workflow.json`.

## Credenciais Necessárias no n8n

1. **Postgres (`Supabase Postgres - Radar Legislativo`):**
   - **Host:** `aws-0-sa-east-1.pooler.supabase.com` *(Session Pooler IPv4 compatível com redes Windows)*
   - **Port:** `5432`
   - **Database:** `postgres`
   - **User:** `postgres.pibefrkcgoplmvkpagda`
   - **Password:** senha definida no Supabase
   - **SSL:** `Require` (ou `Allow`)
2. **Telegram API (`Telegram Bot - Bussola Publica`):**
   - Gere o token com `@BotFather` no Telegram.
   - Substitua `SEU_TELEGRAM_CHAT_ID` nos dois nós do Telegram pelo ID do seu chat/grupo (obtido via `@userinfobot` ou `getUpdates`).
3. Após executar manualmente um teste de sucesso, salve os prints em `docs/prints/` para evidência da entrega.

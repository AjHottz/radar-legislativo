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
   - `Consultar proposicoes criticas (72h)` -> seleciona proposições dos temas monitorados (`Tecnologia, Dados e Inteligência Artificial`, `Sistema Tributário e Fiscal`, `Economia, Mercado Financeiro e Regulação`), com duas regras que vieram da observação do alerta em produção:
     - **Janela de 72h, não 24h.** O alerta dispara às 06h e a Câmara não senta no fim de semana. Com 24h, o alerta de segunda cobriria apenas o domingo e sairia vazio toda semana. Com 72h, a segunda alcança a sexta.
     - **Exclui trâmite sem mérito.** Quando a ementa é puramente procedimental, a trava anti-alucinação faz o modelo responder que se trata de trâmite sem mérito descrito. A classificação está certa, mas não é matéria acionável: sem esse filtro, o alerta saía com a mesma frase repetida em quatro dos cinco itens.
   - `Agregar alertas criticos` + `Enviar alerta diario Telegram` -> consolida em HTML e envia o alerta no Telegram quando há correspondência.

2. **Digest Semanal Executivo (Segunda-feira 08h00 BRT):**
   - `Agendar resumo semanal Seg 08h` -> dispara semanalmente às segundas-feiras às 08:00 (`America/Sao_Paulo`).
   - `Consultar Top 5 semanal (7d)` -> seleciona as 5 proposições mais relevantes dos últimos 7 dias. A ordenação prioriza matéria substantiva (`PL`, `PLP`, `PEC`, `MPV`) antes da similaridade temática, para que o boletim não seja tomado por parecer, substitutivo e requerimento de documento, que são trâmite interno.
   - `Agregar Top 5 semanal` + `Enviar resumo semanal Telegram` -> consolida o Top 5 em HTML e envia o boletim no Telegram.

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

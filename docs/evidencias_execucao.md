# Evidências de Execução (n8n)

> Registro gerado a partir da **API REST da instância n8n**
> (`GET /api/v1/executions/{id}`), não de captura de tela. Cada execução
> abaixo pode ser reaberta na própria instância pelo seu `id` para
> conferência independente.

Workflow: `Pbtgkim2DNO5Hgc0` · gerado em 12/12/2026 16:42 BRT

## Execução `ID#57` · Boletim diario por e-mail (Brevo)

**Status:** `success` · iniciada em 12/12/2026 14:05:12 BRT · duração 15.0s

| # | Nó | Resultado |
|---|---|---|
| 1 | `Agendar pipeline diario 06h` | sucesso |
| 2 | `Executar pipeline Python (8085)` | sucesso |
| 3 | `Consultar dados relatorio diario` | sucesso |
| 4 | `Gerar HTML relatorio diario` | sucesso |
| 5 | `Enviar relatorio diario Brevo` | sucesso |

**Comprovantes de entrega:**

- Pipeline Python retornou `returncode 0`
- Assunto: `Bússola Pública | Radar Legislativo · Edição Diária 12/12/2026`
- E-mail aceito pelo relay Brevo: `<202612121705.39026405688@smtp-relay.mailin.fr>`

## Execução `ID#62` · Alerta diario de temas criticos (Telegram)

**Status:** `success` · iniciada em 12/12/2026 16:23:36 BRT · duração 14.3s

| # | Nó | Resultado |
|---|---|---|
| 1 | `Agendar pipeline diario 06h` | sucesso |
| 2 | `Executar pipeline Python (8085)` | sucesso |
| 3 | `Consultar proposicoes criticas 24h` | sucesso |
| 4 | `Agregar alertas criticos` | sucesso |
| 5 | `Enviar alerta diario Telegram` | sucesso |

**Comprovantes de entrega:**

- Pipeline Python retornou `returncode 0`
- `proposicoes`: 9 itens selecionados
- Mensagem entregue no Telegram: `message_id 20`

## Execução `ID#63` · Top 5 semanal (Telegram)

**Status:** `success` · iniciada em 12/12/2026 16:24:08 BRT · duração 1.2s

| # | Nó | Resultado |
|---|---|---|
| 1 | `Agendar resumo semanal Seg 08h` | sucesso |
| 2 | `Consultar Top 5 semanal (7d)` | sucesso |
| 3 | `Agregar Top 5 semanal` | sucesso |
| 4 | `Enviar resumo semanal Telegram` | sucesso |

**Comprovantes de entrega:**

- `top5`: 5 itens selecionados
- Mensagem entregue no Telegram: `message_id 21`

## Execução `ID#66` · Geracao do boletim HTML (sem envio, para captura)

**Status:** `success` · iniciada em 12/12/2026 16:40:13 BRT · duração 12.7s

| # | Nó | Resultado |
|---|---|---|
| 1 | `Agendar pipeline diario 06h` | sucesso |
| 2 | `Executar pipeline Python (8085)` | sucesso |
| 3 | `Consultar dados relatorio diario` | sucesso |
| 4 | `Gerar HTML relatorio diario` | sucesso |

**Comprovantes de entrega:**

- Pipeline Python retornou `returncode 0`
- Assunto: `Bússola Pública | Radar Legislativo · Edição Diária 12/12/2026`

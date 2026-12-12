# Evidências de Execução (n8n)

> Registro gerado a partir da **API REST da instância n8n**
> (`GET /api/v1/executions/{id}`), não de captura de tela. Cada execução
> abaixo pode ser reaberta na própria instância pelo seu `id` para
> conferência independente.

Workflow: `Pbtgkim2DNO5Hgc0` · gerado em 12/12/2026 19:22 BRT

> **Sobre os nomes dos nós.** As execuções `ID#68` e `ID#67` rodaram antes de o nó de consulta do alerta ser renomeado de `Consultar proposicoes criticas 24h` para `Consultar proposicoes criticas (72h)`, que é como ele aparece no JSON exportado. O nome antigo aparece preservado abaixo porque foi ele que de fato executou naquelas execuções: o registro não foi reescrito para parecer coerente.

## Execução `ID#68` · Pipeline diário completo: ETL + IA, alerta no Telegram e boletim por e-mail

**Status:** `success` · iniciada em 12/12/2026 17:10:00 BRT · duração 17.6s

| # | Nó | Resultado |
|---|---|---|
| 1 | `Agendar pipeline diario 06h` | sucesso |
| 2 | `Executar pipeline Python (8085)` | sucesso |
| 3 | `Consultar proposicoes criticas 24h` | sucesso |
| 4 | `Agregar alertas criticos` | sucesso |
| 5 | `Enviar alerta diario Telegram` | sucesso |
| 6 | `Consultar dados relatorio diario` | sucesso |
| 7 | `Gerar HTML relatorio diario` | sucesso |
| 8 | `Enviar relatorio diario Brevo` | sucesso |

**Comprovantes de entrega:**

- Pipeline Python retornou `returncode 0`
- `proposicoes`: 5 itens selecionados
- Mensagem entregue no Telegram: `message_id 25`
- Assunto: `Bússola Pública | Radar Legislativo · Edição Diária 12/12/2026`
- E-mail aceito pelo relay Brevo: `<202612122010.92971452730@smtp-relay.mailin.fr>`

## Execução `ID#67` · Consolidação semanal: Top 5 no Telegram e boletim por e-mail

**Status:** `success` · iniciada em 12/12/2026 17:08:44 BRT · duração 3.9s

| # | Nó | Resultado |
|---|---|---|
| 1 | `Agendar resumo semanal Seg 08h` | sucesso |
| 2 | `Consultar Top 5 semanal (7d)` | sucesso |
| 3 | `Agregar Top 5 semanal` | sucesso |
| 4 | `Enviar resumo semanal Telegram` | sucesso |
| 5 | `Consultar dados relatorio semanal` | sucesso |
| 6 | `Gerar HTML relatorio semanal` | sucesso |
| 7 | `Enviar relatorio semanal Brevo` | sucesso |

**Comprovantes de entrega:**

- `top5`: 5 itens selecionados
- Mensagem entregue no Telegram: `message_id 24`
- Assunto: `Bússola Pública | Radar Legislativo · Boletim Semanal 12/12/2026`
- E-mail aceito pelo relay Brevo: `<202612122008.16332312198@smtp-relay.mailin.fr>`

## Execução `ID#71` · Alerta crítico após a correção da janela (72h) e do filtro de mérito

**Status:** `success` · iniciada em 12/12/2026 19:19:51 BRT · duração 25.4s

| # | Nó | Resultado |
|---|---|---|
| 1 | `Agendar pipeline diario 06h` | sucesso |
| 2 | `Executar pipeline Python (8085)` | sucesso |
| 3 | `Consultar proposicoes criticas (72h)` | sucesso |
| 4 | `Agregar alertas criticos` | sucesso |
| 5 | `Enviar alerta diario Telegram` | sucesso |

**Comprovantes de entrega:**

- Pipeline Python retornou `returncode 0`
- `proposicoes`: 10 itens selecionados
- Mensagem entregue no Telegram: `message_id 27`

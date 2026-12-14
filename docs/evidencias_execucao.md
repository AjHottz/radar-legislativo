# Evidências de Execução (n8n)

> Registro gerado a partir da **API REST da instância n8n**
> (`GET /api/v1/executions/{id}`), não de captura de tela. Cada execução
> abaixo pode ser reaberta na própria instância pelo seu `id` para
> conferência independente.

Workflow: `Pbtgkim2DNO5Hgc0` · gerado em 12/12/2026 19:22 BRT, ampliado em 14/12/2026 00:39 BRT

> **Sobre os nomes dos nós.** O nó de consulta do alerta já se chamou `Consultar proposicoes criticas 24h`, depois `Consultar proposicoes criticas (72h)` e hoje se chama `Consultar proposicoes criticas (dia util)`; o da consulta semanal passou de `Consultar Top 5 semanal (7d)` para `Consultar Top 5 semanal (semana anterior)`. Cada execução abaixo preserva o nome que de fato executou naquele momento: o registro não foi reescrito para parecer coerente com o JSON atual. As execuções `ID#68`, `ID#67` e `ID#71` são anteriores à correção das janelas temporais descrita no item 10 do `README.md`. `ID#76` e `ID#77` rodaram com a primeira versão dessa correção, ainda **sem** o gate de dia útil e com a semana no padrão ISO; a `ID#76` é, inclusive, um envio de domingo levando as proposições de sexta, que é exatamente a repetição que o gate passou a impedir. As execuções definitivas são `ID#78` e `ID#79`.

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

## Execução `ID#76` · Pipeline diário, primeira versão da janela (sem o gate de dia útil)

**Status:** `success` · iniciada em 13/12/2026 23:33:00 BRT · duração 13.6s

| # | Nó | Resultado | Itens |
|---|---|---|---|
| 1 | `Agendar pipeline diario 06h` | sucesso | 1 |
| 2 | `Executar pipeline Python (8085)` | sucesso | 1 |
| 3 | `Consultar proposicoes criticas (dia util)` | sucesso | 10 |
| 4 | `Agregar alertas criticos` | sucesso | 1 |
| 5 | `Enviar alerta diario Telegram` | sucesso | 1 |
| 6 | `Consultar dados relatorio diario` | sucesso | 1 |
| 7 | `Gerar HTML relatorio diario` | sucesso | 1 |
| 8 | `Enviar relatorio diario Brevo` | sucesso | 1 |

**Comprovantes de entrega:**

- Alerta selecionou 10 proposições, apresentadas em `11/12/2026`
- Mensagem entregue no Telegram: `message_id 30`
- Boletim montado com 6 proposições, apresentadas em `11/12/2026`
- E-mail aceito pelo relay Brevo: `<202612140233.25493592592@smtp-relay.mailin.fr>`

## Execução `ID#77` · Consolidação semanal, ainda no padrão de semana ISO

**Status:** `success` · iniciada em 13/12/2026 23:35:00 BRT · duração 1.8s

| # | Nó | Resultado | Itens |
|---|---|---|---|
| 1 | `Agendar resumo semanal Seg 08h` | sucesso | 1 |
| 2 | `Consultar Top 5 semanal (semana anterior)` | sucesso | 5 |
| 3 | `Agregar Top 5 semanal` | sucesso | 1 |
| 4 | `Enviar resumo semanal Telegram` | sucesso | 1 |
| 5 | `Consultar dados relatorio semanal` | sucesso | 1 |
| 6 | `Gerar HTML relatorio semanal` | sucesso | 1 |
| 7 | `Enviar relatorio semanal Brevo` | sucesso | 1 |

**Comprovantes de entrega:**

- Top 5 selecionou 5 proposições, apresentadas em `2026-11-30`, `2026-12-01`, `2026-12-04`
- Mensagem entregue no Telegram: `message_id 31`
- Boletim montado com 5 proposições, apresentadas em `01/12/2026`, `04/12/2026`, `30/11/2026`
- E-mail aceito pelo relay Brevo: `<202612140235.43543379409@smtp-relay.mailin.fr>`

## Execução `ID#78` · Prova do gate de dia útil: disparo num domingo, sem nenhum envio

**Status:** `success` · iniciada em 13/12/2026 23:46:00 BRT · duração 9.0s

| # | Nó | Resultado | Itens |
|---|---|---|---|
| 1 | `Agendar pipeline diario 06h` | sucesso | 1 |
| 2 | `Executar pipeline Python (8085)` | sucesso | 1 |
| 3 | `Enviar somente em dia util` | sucesso | 0 |

**Comprovantes de entrega:**

- Gate de dia útil: saída verdadeira com 0 item(ns), falsa com 1. Nenhum nó de envio executou.

## Execução `ID#79` · Consolidação semanal, já com a semana de domingo a sábado

**Status:** `success` · iniciada em 13/12/2026 23:48:00 BRT · duração 1.9s

| # | Nó | Resultado | Itens |
|---|---|---|---|
| 1 | `Agendar resumo semanal Seg 08h` | sucesso | 1 |
| 2 | `Consultar Top 5 semanal (semana anterior)` | sucesso | 5 |
| 3 | `Agregar Top 5 semanal` | sucesso | 1 |
| 4 | `Enviar resumo semanal Telegram` | sucesso | 1 |
| 5 | `Consultar dados relatorio semanal` | sucesso | 1 |
| 6 | `Gerar HTML relatorio semanal` | sucesso | 1 |
| 7 | `Enviar relatorio semanal Brevo` | sucesso | 1 |

**Comprovantes de entrega:**

- Top 5 selecionou 5 proposições, apresentadas em `2026-12-07`, `2026-12-08`, `2026-12-09`, `2026-12-10`
- Mensagem entregue no Telegram: `message_id 32`
- Boletim montado com 5 proposições, apresentadas em `07/12/2026`, `08/12/2026`, `09/12/2026`, `10/12/2026`
- E-mail aceito pelo relay Brevo: `<202612140248.14172076194@smtp-relay.mailin.fr>`

## Execução `ID#82` · Semanal com a regra unica: Telegram e e-mail com a mesma lista

**Status:** `success` · iniciada em 14/12/2026 00:26:00 BRT · duração 3.4s

| # | Nó | Resultado | Itens |
|---|---|---|---|
| 1 | `Agendar resumo semanal Seg 08h` | sucesso | 1 |
| 2 | `Consultar Top 5 semanal (semana anterior)` | sucesso | 5 |
| 3 | `Agregar Top 5 semanal` | sucesso | 1 |
| 4 | `Enviar resumo semanal Telegram` | sucesso | 1 |
| 5 | `Consultar dados relatorio semanal` | sucesso | 1 |
| 6 | `Gerar HTML relatorio semanal` | sucesso | 1 |
| 7 | `Enviar relatorio semanal Brevo` | sucesso | 1 |

**Comprovantes de entrega:**

- Top 5 selecionou 5 proposições, apresentadas em `2026-12-07`, `2026-12-08`, `2026-12-09`, `2026-12-10`
- Mensagem entregue no Telegram: `message_id 33`
- Boletim montado com 5 proposições, apresentadas em `07/12/2026`, `08/12/2026`, `09/12/2026`, `10/12/2026`
- E-mail aceito pelo relay Brevo: `<202612140326.62732863070@smtp-relay.mailin.fr>`

## Execução `ID#84` · Diario com a regra unica, numa segunda: o gate libera o envio

**Status:** `success` · iniciada em 14/12/2026 00:35:00 BRT · duração 54.2s

| # | Nó | Resultado | Itens |
|---|---|---|---|
| 1 | `Agendar pipeline diario 06h` | sucesso | 1 |
| 2 | `Executar pipeline Python (8085)` | sucesso | 1 |
| 3 | `Enviar somente em dia util` | sucesso | 1 |
| 4 | `Consultar proposicoes do dia util` | sucesso | 10 |
| 5 | `Agregar alertas criticos` | sucesso | 1 |
| 6 | `Enviar alerta diario Telegram` | sucesso | 1 |
| 7 | `Consultar dados relatorio diario` | sucesso | 1 |
| 8 | `Gerar HTML relatorio diario` | sucesso | 1 |
| 9 | `Enviar relatorio diario Brevo` | sucesso | 1 |

**Comprovantes de entrega:**

- Gate de dia útil: saída verdadeira com 1 item(ns), falsa com 0. Nenhum nó de envio executou.
- Alerta selecionou 10 proposições, apresentadas em `11/12/2026`
- Mensagem entregue no Telegram: `message_id 34`
- Boletim montado com 10 proposições, apresentadas em `11/12/2026`
- E-mail aceito pelo relay Brevo: `<202612140335.43599290842@smtp-relay.mailin.fr>`

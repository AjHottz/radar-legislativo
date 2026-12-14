# Pitch Executivo - Radar Legislativo (Bússola Pública)

> Apresentação executiva em **6 slides**. Este arquivo é o roteiro; o deck visual final é exportado em PDF a partir da apresentação construída sobre este roteiro.

---

## Slide 1: O Problema da Bússola Pública
- **Contexto:** A consultoria fatura **R$ 15.000/mês por cliente** entregando inteligência legislativa semanal, mas operava de forma artesanal sobre dados públicos da Câmara dos Deputados.
- **5 Gargalos Críticos:**
  1. Coletas dispersas em planilhas locais sem banco centralizado.
  2. Perda de histórico estruturado de proposições, votações e despesas.
  3. Classificação temática subjetiva entre analistas.
  4. Alertas dependentes de memória humana (risco de perder pautas de sexta à noite).
  5. Ausência de indicadores quantitativos de atividade parlamentar.

---

## Slide 2: A Solução - Radar Legislativo
- **Proposta de Valor:** Pipeline autônomo de Engenharia de Dados + IA aplicada que transforma dados brutos da Câmara em alertas regulatórios e digests executivos prontos para o cliente.
- **Benefícios Imediatos:**
  - Base única em nuvem (Supabase PostgreSQL 17.12 + `pgvector`), consultável via SQL e conectores de BI.
  - Classificação temática padronizada em **10 temas oficiais** sem intervenção manual.
  - Redução drástica do tempo de triagem dos analistas de RelGov com custo zero de inferência na etapa piloto/MVP.

---

## Slide 3: Arquitetura e Modelagem Dimensional (Star Schema)
- **Pipeline Modular em 5 Camadas ([docs/arquitetura.png](./arquitetura.png)):**
  1. **Extração Resiliente (`src/extract.py`):** Paginação `while`, backoff exponencial em HTTP 429/5xx, checkpoint retomável para 513 deputados e persistência obrigatória em `data/raw/`.
  2. **Qualidade Pandas (`src/transform.py`):** Normalização, deduplicação por chave única, correção da inversão de sinal de `valorLiquido` da API (`24.454` registros normalizados com identidade contábil validada), quarentena dos créditos reais (`276` registros) e preservação de emendas `ano = 0`.
  3. **Data Warehouse (Supabase):** `dim_partidos` (`21`), `dim_deputados` (`513` ativos em `516` linhas, 27 UFs batendo com a bancada; a coluna `ativo` marca quem saiu da cadeira em vez de apagar a linha, que `fato_despesas` referencia), `fato_proposicoes` (`11.664`), `fato_votacoes` (`2.905`), `fato_despesas` (`26.633` válidas, `512` deputados, `R$ 44,24 mi`) e `log_execucoes_pipeline` (auditoria de tokens e custo), com carga idempotente (`ON CONFLICT DO UPDATE`).

---

## Slide 4: IA Aplicada com Governança de Custos
- **Caminho A (Classificação Determinística):** Embeddings `text-embedding-3-small` da OpenAI (1.536 dimensões), cache local dos 10 temas oficiais em `data/cache/temas_embeddings.json`, gerado por [src/ai_enrichment.py](../src/ai_enrichment.py) e não versionado por ser artefato derivado, e atribuição por similaridade de cosseno. Espaço vetorial único em toda a base, garantindo que a busca semântica seja comparável entre quaisquer dois registros.
- **Caminho B (Síntese Executiva):** `gpt-4o-mini` (com trava anti-alucinação) gera resumo de até 3 linhas em linguagem de negócios (impacto regulatório, setor afetado e risco/oportunidade).
- **Resultados e Controle Financeiro:** Piloto obrigatório de 10 itens, medição do custo unitário e projeção antes do lote completo, escalado de forma incremental (`WHERE tema_ia IS NULL`) até **100% das 11.664 proposições classificadas e resumidas**. O custo é medido e gravado por execução em `log_execucoes_pipeline` e publicado automaticamente na síntese do boletim, sem valor fixo em código. Conferido de forma independente no painel de faturamento da OpenAI: **US$ 0,88** no mês, contra uma projeção prévia de `US$ 0,83` feita a partir do custo unitário do primeiro lote.

---

## Slide 5: Automação Autônoma (n8n) e Evidências
- **Workflow Publicado (`Pbtgkim2DNO5Hgc0`):**
  - **Fluxo Diário (06h00 BRT):** Aciona `POST http://127.0.0.1:8085/run-pipeline` -> Supabase (`Consultar proposicoes criticas (dia util)`) -> `Aggregate` -> alerta no Telegram e boletim HTML por e-mail. Validado ao vivo na execução `ID#68` (`17,6s`, Telegram `message_id 25` mais o `messageId` do relay Brevo) e, após o filtro de mérito, na execução `ID#71` (`25,4s`, `10` proposições no `message_id 27`), que rodou com a janela de 72h então vigente.
  - **Digest Semanal (Segundas 08h00 BRT):** Seleciona o Top 5 da última semana completa de domingo a sábado no Supabase, priorizando matéria substantiva, e entrega pelos dois canais. Rodando na segunda `14/12`, a janela é `06/12` a `12/12`. Validado ao vivo na execução `ID#67` (`3,9s`, `5` proposições no `message_id 24` mais o boletim por e-mail).
  - **Correção das janelas temporais:** o boletim diário por e-mail não tinha filtro de data nenhum e repetia as mesmas `6` proposições de maior similaridade todo dia. As CTEs `janela_dia` e `janela_semana` passaram a recortar o dia útil anterior e a última semana de domingo a sábado, com recuo de `3` dias na segunda para alcançar a sexta. O nó `Enviar somente em dia util` (`IF` com `{{ $now.weekday }} <= 5`) completa a regra: sem ele a sexta sairia em três boletins seguidos, porque sábado, domingo e segunda a alcançariam. O gate fica depois da ingestão, que segue diária. Validado ao vivo em `ID#78` (disparo de domingo, nenhum envio executou) e `ID#79` (`message_id 32`, itens de `07/12` a `10/12`). Detalhe e medição no item 10 do `README.md`.
- **Evidências Visuais em `docs/prints/`:**
  - `supabase_dw_ao_vivo.png`, `boletim_email_entregue.png`, `n8n_canvas.png`, `n8n_execucao_diaria.png`, `n8n_execucao_semanal.png`, `telegram_semanal_top5.png` e `telegram_alerta_diario_1de2.png` / `telegram_alerta_diario_2de2.png`.
  - O registro nó a nó, extraído da API REST da instância, está em `docs/evidencias_execucao.md`.

---

## Slide 6: Impacto no Negócio e Próximos Passos
- **Impacto:** Escala comercial mantendo receita de R$ 15 mil/cliente sem aumento linear da equipe, eliminação de atrasos em pautas críticas e histórico auditável no Supabase.
- **Próximos Passos (Fase 2):**
  1. Captura de votos nominais por parlamentar (`/votacoes/{id}/votos`).
  2. Inclusão de dados do Senado Federal e Diário Oficial da União.
  3. Painel executivo de atendimento em Power BI / Streamlit conectado ao Supabase.

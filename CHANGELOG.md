# Changelog

Todas as mudanças relevantes do projeto **Radar Legislativo (Bússola Pública)** serão documentadas neste arquivo.
Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e versionamento semântico.

## [Unreleased]

### Added
- Onda 1: Criados `src/explore.py`, `notebooks/01_exploracao_api.ipynb`, `data/cache/api_exploracao_resumo.json` e DDL Star Schema congelado em `sql/01_schema_star.sql` com suporte `pgvector`, RLS e `log_execucoes_pipeline`.
- Onda 2: Criados `src/config.py` e `src/extract.py` com paginação `while`, backoff exponencial para HTTP 429/5xx, checkpoint retomável em despesas e coleta piloto de 7 dias validada (`21` partidos, `513` deputados, `1.716` proposições, `284` votações, `12.210` despesas).
- Onda 3 (parcial): Criados `src/transform.py`, `src/load.py` e `src/main.py`; transformação Pandas validada no piloto de 7 dias com quarentena explícita de `11.685` registros negativos em `valorLiquido`.
- Onda 4 (código pronto): Criado `src/ai_enrichment.py` com taxonomia de 10 temas, cache local de embeddings (`text-embedding-3-small`), similaridade de cosseno e resumo executivo (`gpt-4o-mini`), aguardando preenchimento de `OPENAI_API_KEY`.
- Onda 5 (artefatos prontos): Criados `n8n/radar_legislativo_workflow.json`, `n8n/README.md` e `src/webhook_runner.py`.
- Onda 6 (parcial): Criados `README.md`, `docs/arquitetura.md` (diagramas Mermaid) e roteiro de 6 slides em `docs/pitch_bussola_publica.md`.
- Onda 0 (concluída): Projeto Supabase `radar-legislativo` (`pibefrkcgoplmvkpagda`, `sa-east-1`) provisionado, `sql/01_schema_star.sql` aplicado via migração `init_star_schema`, conexão `src/check_env.py` validada (`PostgreSQL 17.12`, `pgvector` ativo) e repositório público `AjHottz/radar-legislativo` sincronizado no GitHub.
- Onda 3 (piloto 7d validado): Corrigidos `ensure_schema()` (cursor DBAPI) e `clean_records()` (`pd.isna(value)` para `NaT`) em `src/load.py`; carga piloto de 7 dias (`2026-11-26-piloto7d`) executada 2 vezes no Supabase comprovando idempotência (`21` partidos, `513` deputados, `1.680` proposições, `284` votações, `525` despesas e `2` registros em `log_execucoes_pipeline`).
- Onda 3 (concluída): Carga oficial de 30 dias (`2026-10-27` a `2026-11-26`) executada e validada diretamente no Supabase (`21` partidos, `513` deputados, `7.430` proposições, `2.000` votações, `1.768` despesas válidas, `18.387` despesas negativas separadas em quarentena e `3` registros em `log_execucoes_pipeline`).
- Onda 4 (concluída): Adaptado `src/ai_enrichment.py` para `google-genai` (`gemini-embedding-001` em 1.536 dimensões + `gemini-3.5-flash-lite` com fallback e trava anti-alucinação); piloto de 10 itens revalidado e lote escalado no Free Tier para **348 proposições classificadas** (100% dos `PL`, `PLP`, `PEC` e `MPV` dos últimos 30 dias) e **60 resumos executivos** gravados no Supabase (`US$ 0.00`).

- Onda 5 (concluída): Instância local `n8n@2.49.7` conectada com `NODE_OPTIONS="--dns-result-order=ipv4first"` (workaround IPv6 Windows), credenciais Supabase Session Pooler e Telegram API configuradas, workflow `Monitorar Radar Legislativo e notificar Telegram` (`Pbtgkim2DNO5Hgc0`) publicado e exportado sanitizado em `n8n/radar_legislativo_workflow.json` (`10` nós, `Aggregate` nativo e 2 grupos visuais). Execuções ao vivo `ID#3` (semanal Top 5 em `1.558s`, `message_id: 4`) e `ID#4` (diário com runner `8085` + Gemini `20/20` + 10 alertas em `3m 51.875s`, `message_id: 5`) validadas e registradas com prints em `docs/prints/`.

- Onda 6 (concluída): Gerado diagrama visual `docs/arquitetura.png`, atualizado `README.md` com métricas finais do Supabase (`21` partidos, `513` deputados, `7.430` proposições, `2.004` votações, `1.768` despesas válidas, `368` classificações IA e `80` resumos a `US$ 0.00`), prints do n8n/Telegram e guia de consultas SQL de leitura; exportado deck executivo de 6 slides em `docs/pitch_bussola_publica.pdf`; auditoria Git aprovada sem vazamento de segredos ou arquivos brutos.

- Onda 5 v2 (email HTML): Workflow n8n atualizado (`n8n/radar_legislativo_workflow.json`) para `15` nós: adicionados nós `IF` de guarda para resultados vazios (fluxo diário e semanal), nós `Code` gerando HTML executivo responsivo e nós `Send Email` (SMTP) enviando alerta diário e digest semanal por e-mail HTML além do Telegram. Chave `OPENAI_API_KEY` cadastrada no `.env` local (provedor `openai` pronto; ativação pendente de créditos na conta OpenAI).

- Workflow n8n ativado via REST API (`POST /api/v1/workflows/Pbtgkim2DNO5Hgc0/activate`), status `active: true` confirmado em 2026-12-11. API Key gerada em `Settings > API` do painel local.
- MCP `n8n-local` registrado no Claude Code (escopo global `user`) via `claude mcp add n8n-local n8n-mcp -s user -e N8N_API_KEY -e N8N_API_URL=http://localhost:5678/api/v1`. Pacote correto: `n8n-mcp@2.106.0` (czlonkowski). Status `Connected` confirmado em 2026-12-10.
- Provedor de IA migrado de Gemini para OpenAI (`AI_PROVIDER=openai`, modelos `text-embedding-3-small` + `gpt-4o-mini`): `webhook_runner.py` atualizado para aceitar `ai_provider` via body e passá-lo como variável de ambiente ao subprocess; nó n8n `Executar pipeline Python (8085)` atualizado para `skip_ai: false, ai_provider: "openai"`; `.env.example` atualizado com OpenAI como provedor padrão. E-mail HTML diário validado (layout completo com KPIs, Termômetro Temático, cards de proposições, votações e despesas CEAP) em 2026-12-11.

### Changed (2026-12-14)
- **`dim_deputados` passou a marcar estado em vez de deixar a contagem ambígua.** A dimensão tinha `516` linhas contra as `513` cadeiras da Câmara, porque cobre um período e acumula quem passou pela cadeira, e apagar as `3` linhas excedentes não era opção: `fato_despesas` as referencia por chave estrangeira e `Eunício Oliveira` tem `2` lançamentos de cota (`R$ 1.249,25`). Decisão de Adir: marcar `513` deputados ativos sem excluir nada. Criada a coluna `ativo` (`BOOLEAN NOT NULL DEFAULT TRUE`, com índice e `ALTER TABLE ADD COLUMN IF NOT EXISTS` no DDL idempotente), mantida por `src/load.py` logo após o upsert com `UPDATE dim_deputados SET ativo = (id_deputado = ANY(:ids))` sobre a lista do próprio lote, já que `/deputados` só devolve quem está em exercício. `deputados_ativos_do_lote()` recusa a decisão e preserva o flag quando o lote vem vazio ou abaixo de `500` registros, para que coleta parcial não marque a Câmara inteira como inativa. Resultado conferido no banco: `513` ativos, `3` inativos, e as `27` UFs batendo exatamente com a sua bancada contando só os ativos (antes BA aparecia com `40` para `39` cadeiras e CE com `24` para `22`). O KPI do boletim passou a contar `WHERE ativo` e o rótulo virou "Deputados Ativos". Acrescentados `12` testes em `tests/test_deputados_ativos.py`, com teste de mutação confirmando que remover o guarda de lote parcial derruba `4` deles.

### Fixed (2026-12-12)
- **Despesas de cota parlamentar deixavam de entrar na base por uma regra de qualidade equivocada.** A API da Câmara publica `valorLiquido` com sinal invertido na maioria dos reembolsos (`valorDocumento` positivo, `valorLiquido` negativo de mesmo módulo). A validação "rejeitar valor negativo" descartava 98,5% do lote. Passou a validar a identidade contábil `|valorLiquido| = valorDocumento - valorGlosa`, normalizar o sinal e marcar a linha em `fato_despesas.sinal_corrigido` (coluna nova). Apenas os créditos reais (`valorDocumento` também negativo) seguem em quarentena. `fato_despesas` foi de `1.768` para `26.633` linhas, cobrindo `512` deputados e `R$ 44,24 mi`.
- **A API trunca qualquer consulta em 2.000 registros sem sinalizar.** Com `ordem=DESC`, a consulta de `/proposicoes` por janela perdia silenciosamente os dias mais antigos; faltavam 9 dias (`27/11` a `05/12`) no histórico. A janela passou a ser fatiada em requisições de um dia, com dedup por `id` e alerta em log se algum dia isolado encostar no teto. A base foi reextraída e fechou em `11.664` proposições cobrindo os 46 dias sem lacuna de dia útil.
- **O custo de IA no boletim estava fixo em `US$ 0,00` no template**, embora a medição real já fosse gravada em `log_execucoes_pipeline` desde a primeira execução. O relatório passou a ler `SUM(custo_estimado_usd)` do banco e a publicar também o total de tokens.
- **Literais de tema no SQL do relatório estavam corrompidos por mojibake** e não casavam com nenhum registro, o que anulava a priorização temática do ranking de proposições. Reparados a partir dos valores canônicos do banco.
- **As consultas do Telegram ordenavam só por similaridade de cosseno**, enchendo o alerta diário e o Top 5 semanal de parecer (`PAR`), substitutivo (`SBT`) e requerimento de documento (`RPD`), que são trâmite interno. `PL`, `PLP`, `PEC` e `MPV` passaram a ter precedência.
- **O alerta diário filtrava por `processado_ia_em`**, de modo que um reprocessamento em lote da base antiga viraria alerta. Passou a filtrar por `data_apresentacao`.
- **Timeouts da cadeia estavam menores que a duração real do lote diário de IA.** O nó HTTP do n8n foi de `5` para `30` min e o subprocess do runner de `10` para `25` min, deliberadamente abaixo do nó para que uma retentativa nunca dispare um segundo pipeline sobre as mesmas linhas. `maxTries` do nó de pipeline foi para `1` e os nós Telegram ganharam `retryOnFail`.
- **Verificação TLS havia sido desabilitada** para contornar `CERTIFICATE_VERIFY_FAILED` em rede com proxy. Substituída por `truststore.inject_into_ssl()`, que usa o armazenamento de certificados do sistema operacional e mantém o TLS verificado.
- Espaço vetorial unificado: `1.093` registros classificados com embeddings do Gemini foram reprocessados com `text-embedding-3-small`, para que a busca semântica seja comparável em toda a base.
- `sql/01_schema_star.sql` passou a declarar `sinal_corrigido`, com `ALTER TABLE` idempotente para bases já existentes.
- Cópia versionada do workflow sanitizada (destinatários e `chatId` substituídos por placeholders) e reexportada com os ids dos nós e os `nodeGroups`, para importar intacta.

### Planned
- Entrega final: Submissão na plataforma Xperiun antes de 15/12/2026.

## [0.1.0] - 2026-11-26

### Changed
- **Alinhamento completo de `PRD.md`:** Substituído o rascunho genérico de "Chat RAG interno da Xperiun" pela especificação oficial do **Fase 1 (T02): Projeto Integrador - Radar Legislativo (Bússola Pública)**, incorporando os 5 gargalos operacionais, API da Câmara dos Deputados, janela de dados (7 dias -> 30+ dias), entregáveis e critérios de avaliação extraídos de `DataCast.m4a` e da plataforma Xperiun.
- **Alinhamento completo de `SPEC.md`:** Substituída a stack incorreta (LangChain + Streamlit + Chroma efêmero + modelo inexistente "claude opus 5.5") pela arquitetura real do desafio: Python 3.11+, `requests`, `pandas`, modelo dimensional Star Schema (`dim_partidos`, `dim_deputados`, `fato_proposicoes`, `fato_votacoes`, `fato_despesas`) em PostgreSQL na nuvem (Supabase com `pgvector`), camada de IA via OpenAI (`text-embedding-3-small` + similaridade de cosseno e `gpt-4o-mini` com piloto de 10 itens), orquestração n8n e contrato de `.env.example` / `.gitignore`.
- **Revisão de `Agents.md`:** Corrigidos erros de digitação, links relativos quebrados e referências inexistentes (`docs/`, `contexto/`), adicionando os guardrails oficiais do desafio (exploração prévia, JSON bruto antes do transform, escala 7 -> 30 dias, piloto de custo de 10 proposições, segurança de segredos e padrões de código com leading commas).

### Added
- Criado `PLAN.md` com cronograma em 6 ondas até 15/12/2026, tarefas atômicas, critérios de pronto (DoD) e matriz de riscos.
- Criado `CHANGELOG.md` para rastreabilidade contínua das entregas do projeto.


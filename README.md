# Radar Legislativo (Bússola Pública)

> Pipeline ponta a ponta de Engenharia de Dados, Modelagem Dimensional, IA Aplicada e Automação para Inteligência Legislativa sobre a API Dados Abertos da Câmara dos Deputados.

---

## 1. Contexto de Negócio

A consultoria **Bússola Pública** entrega inteligência legislativa semanal para escritórios de advocacia, áreas de Relações Governamentais e associações setoriais. Antes deste projeto, a operação sofria com 5 gargalos críticos:

1. Coletas manuais dispersas em planilhas locais.
2. Ausência de histórico estruturado de proposições, votações e despesas.
3. Classificação temática subjetiva e inconsistente entre analistas.
4. Alertas críticos dependentes de memória humana.
5. Falta de visibilidade quantitativa sobre volume legislativo e gastos parlamentares.

O **Radar Legislativo** resolve esses 5 pontos com ingestão resiliente em Python, armazenamento em Data Warehouse dimensional na nuvem (Supabase PostgreSQL 17 + `pgvector`), classificação temática por embeddings com resumo executivo via IA (OpenAI `text-embedding-3-small` + `gpt-4o-mini`, com suporte alternativo a Gemini Free Tier) e orquestração automatizada no n8n com entregas no Telegram e por e-mail HTML executivo (Brevo).

---

## 2. Arquitetura do Pipeline

![Arquitetura do Pipeline Radar Legislativo](./docs/arquitetura.png)

> O diagrama é gerado por código, em `scripts/gerar_arquitetura.py` (`pip install pillow && python scripts/gerar_arquitetura.py`). Número publicado dentro de imagem envelhece sem aviso, então a figura é regerada junto com o resto quando o pipeline muda.

```text
API Camara v2 (/partidos, /deputados, /proposicoes, /votacoes, /despesas)
   |
   v
[Extracao Resiliente - src/extract.py]
   - Paginacao via link rel="next" + retry/backoff exponencial (HTTP 429/5xx)
   - Checkpoint retomavel por deputado + persistencia em data/raw/<entidade>/<data>.json
   |
   v
[Transformacao & Qualidade - src/transform.py]
   - Normalizacao Pandas (pd.json_normalize) + deduplicacao por chave unica
   - Quarentena explicita de despesas negativas (valorLiquido < 0) e validacao de datas
   |
   v
[Data Warehouse Cloud - Supabase PostgreSQL 17.12 + pgvector]
   - Star Schema: dim_partidos, dim_deputados, fato_proposicoes, fato_votacoes, fato_despesas
   - Carga idempotente (INSERT ... ON CONFLICT DO UPDATE) + tabela log_execucoes_pipeline
   |
   v
[Camada de IA - src/ai_enrichment.py]
   - Caminho A: text-embedding-3-small (1536d) + cosseno contra 10 temas em cache
   - Caminho B: gpt-4o-mini para resumo executivo (max 3 linhas)
   - Provedor alternativo Gemini Free Tier disponivel via AI_PROVIDER=gemini
   |
   v
[Orquestracao n8n - n8n/radar_legislativo_workflow.json + src/webhook_runner.py]
   - Cron diario 06h00 BRT -> Runner HTTP 8085 -> IF "Enviar somente em dia util" (seg a sex)
       -> Alerta critico (Telegram HTML) + Relatorio executivo HTML por e-mail (Brevo)
       -> janela: dia util anterior (na segunda, alcanca a sexta)
   - Cron semanal Seg 08h00 BRT -> Digest Top 5 (Telegram HTML) + Boletim semanal HTML por e-mail (Brevo)
       -> janela: ultima semana completa, de domingo a sabado
```

Diagramas Mermaid adicionais em [docs/arquitetura.md](./docs/arquitetura.md).

---

## 3. Modelo Dimensional (Star Schema)

DDL completo e idempotente em [sql/01_schema_star.sql](./sql/01_schema_star.sql) (aplicado no projeto Supabase `radar-legislativo`, `pibefrkcgoplmvkpagda`):

### Visão Geral e Relacionamentos

| Tabela | Tipo | Chave Primária | Relacionamentos | Volume Verificado |
|---|---|---|---|---|
| `dim_partidos` | Dimensão | `id_partido` (`INTEGER`) | Referência lógica por `dim_deputados.id_partido` | `21` |
| `dim_deputados` | Dimensão | `id_deputado` (`INTEGER`) | Pai de `fato_despesas` (`FK id_deputado -> dim_deputados.id_deputado`) | `513` ativos (27 UFs) em `516` linhas, ver nota abaixo |
| `fato_proposicoes` | Fato | `id_proposicao` (`BIGINT`) | Referenciada logicamente por `fato_votacoes.id_proposicao` | `11.664` (100% com tema e resumo de IA) |
| `fato_votacoes` | Fato | `id_votacao` (`VARCHAR(100)`) | Referência lógica indexada `id_proposicao` (sem FK bloqueante) | `2.905` |
| `fato_despesas` | Fato | `id_despesa` (`BIGSERIAL`) | `FK id_deputado -> dim_deputados(id_deputado)` + `UNIQUE uq_despesa_doc` | `26.633` (`512` deputados, `R$ 44,24 mi`) |
| `log_execucoes_pipeline` | Governança | `id_execucao` (`BIGSERIAL`) | Auditoria de tokens e custo por execução de ETL e IA | custo medido acumulado em `custo_estimado_usd` |

> **`513` deputados ativos em `516` linhas: a coluna `ativo`.** A Câmara tem `513` cadeiras, e o endpoint `/deputados` devolve exatamente `513` registros a cada chamada, que são os parlamentares em exercício no instante da coleta (o QA da carga registra isso em `data/cache/transform_qa_2026-12-14.json`, `dim_deputados.lidos: 513`). A dimensão, porém, cobre um período, não um instante: ela acumula quem passou pela cadeira, porque `fato_despesas` referencia a linha por chave estrangeira e apagar o registro levaria a despesa junto.
>
> A saída não é escolher entre os dois números, é marcar o estado. `dim_deputados.ativo` (`BOOLEAN NOT NULL DEFAULT TRUE`) guarda quem a API devolveu na última carga, e `src/load.py` o mantém logo depois do upsert, com um `UPDATE dim_deputados SET ativo = (id_deputado = ANY(:ids))` sobre a lista do próprio lote. Nada é excluído: a dimensão tem `516` linhas, `513` com `ativo = true` e `3` com `ativo = false`.
>
> Os `3` inativos são `Alex Santana` (BA, Republicanos), `Eunício Oliveira` (CE, MDB) e `José Guimarães` (CE, PT), titulares que deixaram a cadeira dentro da janela carregada. Note a direção do efeito: os excedentes são quem saiu, não os suplentes, que estão dentro dos `513` ativos porque a API passou a devolvê-los. A conferência que fecha o argumento é por UF: contando só os ativos, as `27` UFs batem exatamente com a sua bancada (BA com `39`, CE com `22`), sendo que antes do flag BA aparecia com `40` e CE com `24`.
>
> **Guarda contra lote parcial.** `deputados_ativos_do_lote()` devolve `None` e preserva o flag quando o lote vem vazio (a carga rodou sem a entidade deputados, o que acontece de verdade: o QA de `14/12/2026` traz `lidos: 0` em três entidades) ou quando traz menos de `500` registros, que seria paginação incompleta e não renovação de mandato. Sem esse guarda, uma coleta falha marcaria a Câmara inteira como inativa.
>
> **Efeito nas métricas de cota.** `fato_despesas` cobre `512` deputados distintos, que se dividem em `511` ativos mais `1` inativo (`Eunício Oliveira`, com `2` lançamentos somando `R$ 1.249,25`). Os `4` sem nenhum lançamento no período se dividem em `2` ativos e `2` inativos. Para que o leitor do e-mail não leia `512` como "512 de 513 ativos", o rótulo do cartão de cota é `512 deputados com despesa no período`, e não `512 deputados cobertos`: o denominador de `512` é a dimensão inteira, não a bancada ativa.

### Detalhamento das Colunas por Tabela

- **`dim_partidos`:** `id_partido` (PK), `sigla`, `nome`, `uri`, `atualizado_em`.
- **`dim_deputados`:** `id_deputado` (PK), `nome`, `id_partido`, `sigla_partido`, `sigla_uf`, `email`, `url_foto`, `id_legislatura`, `uri`, `ativo` (`BOOLEAN NOT NULL DEFAULT TRUE`, mantido pela carga), `atualizado_em` (índices em `sigla_partido`, `sigla_uf` e `ativo`).
- **`fato_proposicoes`:** `id_proposicao` (PK), `sigla_tipo`, `cod_tipo`, `numero`, `ano`, `ementa`, `data_apresentacao`, `uri`, `tema_ia`, `similaridade_tema` (`NUMERIC(6,4)`), `resumo_executivo`, `embedding` (`VECTOR(1536)`), `processado_ia_em`, `atualizado_em` (índices em `data_apresentacao DESC` e `tema_ia`).
- **`fato_votacoes`:** `id_votacao` (PK), `id_proposicao`, `proposicao_objeto`, `uri_proposicao_objeto`, `data_votacao`, `data_hora_registro`, `sigla_orgao`, `descricao`, `aprovacao`, `uri`, `atualizado_em` (índices em `data_hora_registro DESC` e `id_proposicao`).
- **`fato_despesas`:** `id_despesa` (PK), `id_deputado` (FK -> `dim_deputados`), `ano`, `mes`, `tipo_despesa`, `tipo_documento`, `cod_documento`, `num_documento`, `data_documento`, `nome_fornecedor`, `cnpj_cpf_fornecedor`, `valor_documento` (`CHECK >= 0`), `valor_liquido` (`CHECK >= 0`), `valor_glosa` (`CHECK >= 0`), `parcela`, `url_documento`, `sinal_corrigido` (`BOOLEAN`), `atualizado_em` + `UNIQUE (id_deputado, cod_documento, num_documento, parcela, valor_liquido)`.
  - `sinal_corrigido = TRUE` marca a linha cujo `valorLiquido` veio invertido da API e foi normalizado pelo pipeline (ver seção 4, item 6). A marca permite auditar quanto da base dependeu da correção: `SELECT sinal_corrigido, COUNT(*), SUM(valor_liquido) FROM fato_despesas GROUP BY 1`.
- **`log_execucoes_pipeline`:** `id_execucao` (PK), `etapa`, `janela_dias`, `registros_lidos`, `registros_rejeitados`, `registros_carregados`, `tokens_ia`, `custo_estimado_usd`, `status`, `detalhes` (`JSONB`), `executado_em`.

---

## 4. Decisões Técnicas, Descobertas da API e Porquês

1. **Por que Star Schema em PostgreSQL + `pgvector` (Supabase) em vez de arquivos locais ou banco puramente vetorial:**
   - Separa dimensões cadastrais (`dim_partidos`, `dim_deputados`) das tabelas transacionais (`fato_proposicoes`, `fato_votacoes`, `fato_despesas`), viabilizando tanto agregações analíticas via SQL/BI quanto busca semântica via `VECTOR(1536)` no mesmo banco gerenciado.
2. **Por que classificar os 10 temas via embeddings + similaridade de cosseno antes do LLM:**
   - Classificar via prompt livre de LLM para cada item seria mais lento, mais caro e sujeito a variação de rótulos. Vetorizando os 10 temas oficiais uma única vez, a classificação é determinística, padronizada e tem custo quase zero por lote. Os vetores dos temas ficam em cache local no arquivo `data/cache/temas_embeddings.json`, gerado por [src/ai_enrichment.py](./src/ai_enrichment.py) na primeira execução e chaveado por provedor e modelo, de forma que a troca de provedor invalida o cache em vez de misturar espaços vetoriais incompatíveis. O arquivo não é versionado (regra em [.gitignore](./.gitignore)): é artefato derivado, reconstruído sozinho ao rodar o pipeline.
3. **Por que adotar OpenAI como provedor principal com suporte alternativo a Gemini Free Tier (`src/ai_enrichment.py`):**
   - O pipeline usa `text-embedding-3-small` (embeddings 1.536d, US$ 0.02/1M tokens) e `gpt-4o-mini` (resumo executivo, US$ 0.15/1M in) como padrão (`AI_PROVIDER=openai`). O suporte a Gemini Free Tier (`gemini-embedding-001` + `gemini-3.5-flash-lite` com retry HTTP 429) permanece disponível como alternativa de custo zero via `AI_PROVIDER=gemini`. O provedor é selecionável por variável de ambiente ou pelo parâmetro `ai_provider` enviado pelo n8n ao `webhook_runner.py`.
4. **Por que `fato_votacoes.id_proposicao` não tem `FOREIGN KEY` rígida para `fato_proposicoes`:**
   - Na exploração prévia (`src/explore.py` e `notebooks/01_exploracao_api.ipynb`), descobrimos que votações atuais frequentemente referenciam proposições protocoladas em anos anteriores fora da janela de 30 dias. A coluna permanece indexada para `JOIN`, evitando falhas de integridade na carga incremental.
5. **Por que preservar proposições com `ano = 0`:**
   - Emendas e substitutivos (`SBT`, `EMC`, `PRL`) retornam `ano = 0` na API oficial; descartá-los perderia movimentação relevante.
6. **Descoberta: a API inverte o sinal de `valorLiquido` na maioria das despesas CEAP (`src/transform.py`):**
   - Em `24.730` dos `26.896` registros coletados na janela de 46 dias, `valorDocumento` vem positivo e `valorLiquido` vem com o mesmo módulo, porém negativo. Aplicar a regra ingênua "rejeitar `valorLiquido < 0`" descartava **98,5% da base de despesas**, reduzindo `fato_despesas` a uma fracao da base e inviabilizando qualquer análise de CEAP.
   - Tratamento adotado: validamos a identidade contábil `|valorLiquido| == valorDocumento - valorGlosa`. Ela se confirma em `24.455` registros, que têm o sinal normalizado e ficam marcados em `sinal_corrigido` para auditoria. Os `276` registros restantes têm `valorDocumento` também negativo (créditos reais) e seguem rejeitados e em quarentena (`data/cache/quarantine_despesas_*.json`), atendendo ao RF-03 pela via "sinalizar" em vez de "descartar".
   - Impacto: `fato_despesas` passou de `1.888` para `26.633` linhas, com `24.454` sinais normalizados, cobrindo `512` deputados e `R$ 44,24 mi` auditáveis.
7. **Descoberta: a API trunca qualquer consulta em 2.000 registros (`src/extract.py`):**
   - A consulta de `/proposicoes` por janela única retornava exatamente `2.000` itens, cobrindo apenas os 4 dias mais recentes de uma janela de 7 (o corte é silencioso: não há erro nem sinalização nos `links`). Com `ordem=DESC`, os dias mais antigos da janela eram perdidos.
   - Tratamento adotado: a janela é fatiada em requisições de **um dia**, cada uma bem abaixo do teto, com deduplicação por `id` ao final e log de alerta caso algum dia isolado encoste nos 2.000. A mesma janela de 7 dias passou a retornar `2.253` proposições.
8. **Por que `truststore` em vez de desabilitar a verificação TLS:**
   - Em redes com proxy corporativo, o `certifi` embarcado no `requests` não resolve a cadeia e a coleta falha com `CERTIFICATE_VERIFY_FAILED`. Em vez de usar `verify=False` (que anula a proteção contra interceptação), `truststore.inject_into_ssl()` delega a validação ao armazenamento de certificados do sistema operacional, mantendo o TLS verificado.
9. **Por que `ThreadPoolExecutor`, JSON bruto em `data/raw/`, Session Pooler IPv4 e `--dns-result-order=ipv4first`:**
   - `/deputados/{id}/despesas` impõe rate limit (`429`) sob concorrência: persistir JSON bruto antes da transformação garante reprocessamento offline sem nova coleta. No Windows sem rota IPv6 externa, o Session Pooler IPv4 (`aws-0-sa-east-1.pooler.supabase.com:5432`) e `NODE_OPTIONS="--dns-result-order=ipv4first"` garantem estabilidade para Postgres e Telegram API.
10. **Defeito encontrado e corrigido: o boletim "diário" não era diário (`n8n/radar_legislativo_workflow.json`):**
   - A consulta `Consultar dados relatorio diario` não tinha filtro de data nenhum. O `top_props` ordenava as `11.664` proposições da base inteira por similaridade temática e cortava as `6` primeiras. Como ranking e base praticamente não mudam de um dia para o outro, o boletim enviado por e-mail repetia as mesmas 6 proposições todo dia: era diário apenas no horário de disparo. O alerta do Telegram tinha janela, mas rolante de `72h`, o que fazia a mesma proposição reaparecer em até três alertas consecutivos.
   - Tratamento adotado: duas CTEs explícitas. `janela_dia` recorta o dia útil anterior fechado, recuando `3` dias na segunda (para alcançar a sexta e varrer junto o fim de semana) e `2` no domingo, e serve tanto ao alerta quanto ao boletim diário. `janela_semana` recorta a última semana completa de **domingo a sábado**: rodando na segunda `14/12`, a janela é `06/12` a `12/12`. Os filtros comparam `data_apresentacao` (timestamptz) contra o limite convertido de data de São Paulo, e não a coluna truncada, para preservar o uso do índice `idx_fato_proposicoes_data`.
   - **Um gate de dia útil, não só a janela.** A janela sozinha não basta: o sábado mandaria a sexta, o domingo mandaria sexta e sábado, e a segunda mandaria os três, de modo que a sexta sairia em três boletins seguidos, que é justamente o defeito das 72h rolantes. O nó `Enviar somente em dia util` (`IF` com `{{ $now.weekday }} <= 5`) barra o envio no fim de semana. O gatilho continua diário de propósito, para que a ingestão não perca o que a Câmara protocola na sexta à tarde: o gate fica **depois** do nó de ingestão, não antes.
   - **Por que não existe recuo de segurança para período sem atividade.** Uma versão intermediária recuava o início da janela até o último dia que tivesse proposição, para nunca mandar boletim vazio. Isso reintroduzia o defeito original em escala menor: durante o recesso parlamentar o início ficaria congelado no último dia útil e o boletim repetiria as mesmas proposições todo dia por semanas. Feriado, ponte e recesso agora produzem janela vazia mesmo, o que é o retrato fiel do fato: a Câmara não trabalhou. O alerta do Telegram simplesmente não dispara (sem itens, os nós seguintes não executam) e o e-mail troca a seção de proposições por um aviso explícito, comportamento verificado nos dois sentidos (lista vazia produz o aviso, lista preenchida não).
   - **Comportamento da janela vazia, verificado e não suposto.** Para confirmar que período sem atividade não gera alerta com conteúdo indefinido, foi criado um workflow descartável na própria instância, com um nó Postgres `v2.8` em `executeQuery` rodando `SELECT ... WHERE false` seguido de um `Aggregate`. Na execução `ID#80`, a consulta emitiu `0` itens e **o `Aggregate` não chegou a executar**: o ramo para sozinho, que é exatamente o desejado. O workflow de teste foi removido em seguida.
   - Medição que fundamentou a janela, simulada sobre `21` dias corridos da base: o pool do alerta ficou entre `11` e `109` proposições em 20 dos 21 dias, folgado para o `LIMIT 10`. A exceção foi a segunda de `23/11`, cuja janela (`20` a `22/11`) cai sobre o feriado da Consciência Negra mais o fim de semana e rende `0` itens críticos, caso em que o alerta corretamente não sai. O pool do boletim semanal, medido em 6 janelas, ficou entre `692` e `2.129`, folgado para o `LIMIT 5`.

11. **Telegram e e-mail selecionavam de formas diferentes no mesmo fluxo (`n8n/radar_legislativo_workflow.json`):**
   - Além da janela, os dois canais divergiam em tudo o que importa. O alerta diário restringia a `4` temas e aplicava um filtro de mérito; o boletim diário abria todos os temas e não filtrava nada; as ordenações divergiam em quase todos os nós e os limites eram `10` e `6`. O mesmo dia podia render listas diferentes no Telegram e no e-mail, o que é indefensável num produto em que os dois canais dizem reportar a mesma coisa.
   - Tratamento adotado: uma **regra única** nos quatro nós de consulta, variando apenas a janela e o `LIMIT` (`10` no diário, `5` no semanal). Mesmo `WHERE`, mesmo `ORDER BY`. A igualdade é verificada contra o banco, comparando as listas item a item, e confirmada ao vivo nas execuções `ID#82` e `ID#84`.
   - **O filtro de mérito por texto não funcionava, e medir mostrou o tamanho do buraco.** Ele casava trechos do resumo gerado pela IA (`'%puramente procedimental%'` e afins), mas a redação do modelo varia: "estritamente procedimental" escapa de "puramente procedimental". Medido sobre a base: escapavam `92%` dos substitutivos (`SBT`), `97%` das indicações (`INC`), `84%` dos requerimentos de informação (`RIC`) e `81%` das emendas (`EMC`). Na prática, metade do alerta diário saía como `PAR 1/0` e `SBT-A 1/0`, pareceres de comissão que a API devolve com `numero = 1` e `ano = 0`, ou seja, sem identificação útil para o leitor.
   - A correção foi trocar a camada principal por um corte **estrutural** em `sigla_tipo`, que vem pronto da API e não depende de texto gerado: passam `PL`, `PLP`, `PEC`, `MPV`, `PDL`, `PDC` e `PLV`. O filtro textual continua como segunda camada. O pool aguenta com folga: medido em `14` dias úteis, ficou entre `17` e `82` itens para um `LIMIT` de `10`. Depois da correção, os `10` itens do alerta de `11/12` passaram a ser todos `PL`, `PLP` e `PDL` com número e ano reais.
   - Consequência de nomenclatura: o nó `Consultar proposicoes criticas (dia util)` virou `Consultar proposicoes do dia util` e o título da mensagem deixou de ser "Alerta de Temas Críticos", que ficaria enganoso agora que a seleção cobre os 10 temas e apenas ordena os monitorados primeiro.

---

## 5. Camada de IA e Prompts Utilizados

- **Taxonomia Oficial (10 Temas):** Saúde Pública; Sistema Tributário e Fiscal; Trabalho e Previdência; Tecnologia, Dados e Inteligência Artificial; Meio Ambiente, Energia e Clima; Economia, Mercado Financeiro e Regulação; Segurança Pública e Justiça; Educação, Ciência e Cultura; Infraestrutura, Transportes e Cidades; Agronegócio e Desenvolvimento Regional.
- **System Prompt (`SUMMARY_SYSTEM_PROMPT` em [src/ai_enrichment.py](./src/ai_enrichment.py#L43-L51)):**
  > "Voce e um analista senior de inteligencia legislativa da consultoria Bussola Publica. Baseie-se EXCLUSIVAMENTE na ementa oficial informada. Nunca invente ou suponha o merito de um projeto citado apenas por numero. Se a ementa for puramente procedimental (sem descrever o merito da materia), responda em 1 frase objetiva informando que se trata de tramite/parecer sem merito detalhado na ementa. Caso haja merito descrito, resuma em NO MAXIMO 3 linhas corridas (sem titulo nem markdown excessivo), em portugues claro de negocios, destacando impacto regulatorio, setor afetado e risco ou oportunidade para empresas."
- **User Prompt (`user_prompt` em [src/ai_enrichment.py](./src/ai_enrichment.py#L230-L234)):**
  ```text
  Proposicao: {sigla_tipo} {numero}/{ano}
  Tema classificado: {tema_ia}
  Ementa oficial: {ementa}
  ```
- **Governança de Custos (medida em `log_execucoes_pipeline`, não estimada):** Seleção incremental apenas onde `tema_ia IS NULL` (priorizando `PL`, `PLP`, `PEC` e `MPV`). Toda execução grava tokens e custo, então os números abaixo são auditáveis no próprio banco com `SELECT id_execucao, etapa, registros_carregados, tokens_ia, custo_estimado_usd FROM log_execucoes_pipeline WHERE etapa LIKE 'ai_%' ORDER BY executado_em`.

| Etapa | Execução | Proposições | Tokens | Custo medido |
|---|---|---|---|---|
| Piloto obrigatório (RF-04) | `id 4`, 27/11 | `10` | `2.313` | `US$ 0,00` (Gemini Free Tier) |
| Piloto confirmatório | `id 5`, 27/11 | `10` | `3.287` | `US$ 0,00` (Gemini Free Tier) |
| Primeiro lote OpenAI | `id 16`, 12/12 | `500` | `187.467` | `US$ 0,035406` |

  - **Piloto em dois estágios:** o piloto de 10 itens exigido pelo RF-04 rodou no Gemini Free Tier, validando o fluxo (classificação, resumo e gravação) a custo zero antes de qualquer gasto. A troca para OpenAI veio depois, para cumprir a especificação de `text-embedding-3-small` do RF-04 e manter um espaço vetorial único na base.
  - **Custo unitário medido e projeção:** o primeiro lote OpenAI (`id 16`) mediu `US$ 0,035406` para `500` proposições, ou seja `US$ 0,0000708` por item. Projetando esse unitário sobre a base atual (`11.664` proposições), o custo projetado ficou em `~US$ 0,83`. A fatura real fechou em `US$ 0,88`, uma diferença de `6%` para cima, o que valida o método: medir o unitário num lote pequeno antes de liberar o lote inteiro deu uma previsão confiável do gasto, que é justamente o que o RF-04 pede. A conferência no painel está logo abaixo.
  - **Realizado:** o acumulado real sai de `SELECT SUM(custo_estimado_usd) FROM log_execucoes_pipeline` e é publicado automaticamente na síntese executiva do boletim diário, sem valor fixo em código.
  - **Throughput:** workers paralelos por partição de `id_proposicao % worker_total` via `--worker-id` / `--worker-total`, sem sobreposição e sem lock de banco.

#### Conferência Independente no Painel de Faturamento da OpenAI

O RF-04 pede que o custo seja verificado na plataforma do provedor, não apenas no log do próprio pipeline. Captura do painel da conta em 13/12/2026:

![Painel de faturamento da OpenAI](./docs/prints/openai_faturamento.png)

| Fonte | Tokens | Custo |
|---|---|---|
| Painel da OpenAI (gasto de dezembro) | `2.991.570` em `13.283` requisições | **`US$ 0,88`** de um teto de `US$ 100,00` |
| `log_execucoes_pipeline` (provedor `openai`) | `3.995.282` | `US$ 0,7203` em `16` execuções |

As duas medições não coincidem, e a diferença tem explicação:

- **Tokens.** A visão capturada está filtrada em *Responses e Chat Completions*, e o contador de requisições (`13.283`) é idêntico ao dessa categoria. Ou seja, esse total não inclui as chamadas de embedding, que são faturadas à parte. O log soma as duas camadas (`gpt-4o-mini` mais `text-embedding-3-small`), por isso registra mais tokens.
- **Requisições.** São `13.283` chamadas de chat para `11.664` proposições na base. As `1.619` excedentes são os pilotos, as retentativas e os lotes que foram interrompidos antes de terminar.
- **Custo.** É exatamente aí que nasce a diferença de `US$ 0,16`. A plataforma cobra toda chamada que saiu. O log só grava a linha quando a execução conclui, então um lote interrompido no meio consome tokens que nunca entram no acumulado. **O número da plataforma (`US$ 0,88`) é o custo real do projeto**; o do log é o custo atribuível às execuções que terminaram.

A conclusão de negócio não muda: classificar e resumir `11.664` proposições com IA custou menos de um dólar, e o gasto está em `0,88%` do limite configurado na conta. Mas o par de números é mais útil que um só, porque mostra que o log serve para atribuir custo por execução, e não para substituir a fatura.

Por isso o boletim enviado ao cliente rotula o valor como **"Custo de IA rastreado pelo pipeline"**, e não como custo acumulado: o número que ele exibe (`US$ 0,7203`) vem de `SELECT SUM(custo_estimado_usd) FROM log_execucoes_pipeline` e é o que o próprio pipeline mediu nas execuções que concluíram. O rótulo anterior dizia "custo acumulado da camada de IA", o que prometia ser a fatura e divergia dela em `US$ 0,16`.

---

## 6. Evidências do Banco (Supabase) e Automação (n8n + Telegram)

### Data Warehouse Consultado ao Vivo pelo Endpoint Público

Captura de uma consulta executada no navegador contra o endpoint REST do Supabase, usando a mesma chave publicável e as mesmas URLs listadas na seção 8. Qualquer avaliador pode reproduzir a consulta e obter o estado do banco naquele instante.

![Data Warehouse consultado ao vivo](./docs/prints/supabase_dw_ao_vivo.png)

### Entrega ao Cliente: Boletim Diário em HTML

Renderização do HTML exatamente como gerado pelo nó `Gerar HTML relatorio diario` e enviado pelo Brevo: síntese executiva com custo de IA lido do banco, termômetro temático por embeddings, proposições prioritárias com resumo gerado por IA, radar de votações e inteligência de despesas da cota parlamentar.

![Boletim diário entregue por e-mail](./docs/prints/boletim_email_entregue.png)

### Estrutura das Tabelas no Supabase e Canvas do Workflow (`Pbtgkim2DNO5Hgc0`)

| Tabelas no Supabase | Canvas do workflow n8n |
|---|---|
| ![Supabase Table Editor](./docs/prints/supabase_tabelas.png) | ![Canvas do Workflow n8n](./docs/prints/n8n_canvas.png) |

### Execuções Validadas ao Vivo

Cada ramo entrega pelos **dois canais numa única execução**: alerta no Telegram e boletim HTML por e-mail. O registro nó a nó, extraído da API REST da própria instância (`GET /api/v1/executions/{id}`), está em **[docs/evidencias_execucao.md](./docs/evidencias_execucao.md)**.

| Execução | Fluxo | Resultado | Comprovantes de entrega |
|---|---|---|---|
| `ID#68` | Pipeline diário completo (8 nós) | `success` em `17,6s` | Telegram `message_id 25` + `messageId` do relay Brevo |
| `ID#67` | Consolidação semanal (7 nós) | `success` em `3,9s` | Telegram `message_id 24` + `messageId` do relay Brevo, com os `5` itens do Top 5 |
| `ID#71` | Ramo do alerta crítico, já com o filtro de mérito e a janela de 72h então vigente (5 nós) | `success` em `25,4s` | Telegram `message_id 27`, com `10` proposições selecionadas |
| `ID#76` | Pipeline diário, primeira versão da janela, ainda sem o gate (8 nós) | `success` em `13,6s` | Telegram `message_id 30` com `10` proposições + Brevo `<202612140233.25493592592@smtp-relay.mailin.fr>`, com as `6` do boletim. Todas as `16` são de `11/12`, a sexta que é o dia útil anterior ao disparo |
| `ID#77` | Consolidação semanal, ainda com a semana ISO (7 nós) | `success` em `1,8s` | Telegram `message_id 31` + Brevo `<202612140235.43543379409@smtp-relay.mailin.fr>`, com `5` itens de `30/11` a `04/12` |
| `ID#78` | **Prova do gate de dia útil**, disparada num domingo (3 nós) | `success` em `9,0s` | A ingestão rodou normalmente, o `IF` caiu na saída falsa (`0` itens na verdadeira, `1` na falsa) e **nenhum nó de envio executou**: nada foi para o Telegram nem para o Brevo |
| `ID#79` | Consolidação semanal com a semana de domingo a sábado, antes da regra única (7 nós) | `success` em `2,1s` | Telegram `message_id 32` + Brevo `<202612140248.14172076194@smtp-relay.mailin.fr>`, com os `5` itens de `07/12` a `10/12`, todos dentro da janela `06/12` a `12/12` |

| `ID#82` | Semanal **com a regra única**, Telegram e e-mail comparados item a item (7 nós) | `success` em `3,4s` | Telegram `message_id 33` + Brevo `<202612140326.62732863070@smtp-relay.mailin.fr>`. As duas listas saíram idênticas: `PEC 26`, `PLP 337`, `PLP 340`, `PL 6144`, `PLP 338` |
| `ID#84` | Diário **com a regra única**, numa segunda-feira (9 nós) | `success` em `54,2s` | O `IF` caiu na saída verdadeira (`1` item na verdadeira, `0` na falsa), fechando a prova do gate nos dois sentidos junto com a `ID#78`. Telegram `message_id 34` + Brevo `<202612140335.43599290842@smtp-relay.mailin.fr>`, com as mesmas `10` proposições nos dois canais, todas de `11/12` e todas `PL`, `PLP` ou `PDL` |

> Todas as execuções acima a partir da `ID#76` foram disparadas pelo próprio agendador da instância, não por chamada manual: os gatilhos foram apontados para um horário imediato, o workflow reativado para o scheduler recarregar, e depois restaurados para `06h00` e segunda `08h00`. É o caminho de produção de verdade, e não um atalho de teste.
>
> `ID#76` e `ID#77` rodaram **antes** do gate de dia útil e da correção da semana para domingo a sábado. A `ID#76` é, inclusive, um envio de domingo levando as proposições de sexta: exatamente a repetição que o gate passou a impedir. Ficam registradas como estão, sem reescrita.

### Execução Diária (`ID#68`): ETL, camada de IA, alerta crítico e boletim por e-mail
![Execucao diaria no n8n](./docs/prints/n8n_execucao_diaria.png)

### Execução Semanal (`ID#67`): Top 5 da semana no Telegram e boletim por e-mail
Repare no contador `5 items` saindo do nó de consulta semanal, à época chamado `Consultar Top 5 semanal (7d)`: é a seleção exigida pelo RF-05, já priorizando matéria substantiva.

![Execucao semanal no n8n](./docs/prints/n8n_execucao_semanal.png)

### Mensagens Recebidas em Tempo Real no Telegram (`@radar_legislativo_22005bot`)

**Resumo semanal (`ID#67`, Top 5):** a seleção do RF-05, com tipo, tema atribuído por embeddings, aderência e link direto para a ficha de tramitação na Câmara.

![Resumo semanal Top 5 no Telegram](./docs/prints/telegram_semanal_top5.png)

**Alerta de temas críticos (10 proposições):** mensagem posterior à correção da janela e do filtro de mérito descrita na seção 4. As duas capturas cobrem a mesma mensagem, do item 1 ao 10. A execução `ID#71` reproduz exatamente essa seleção, já com o nó renomeado para `Consultar proposicoes criticas (72h)`.

| Itens 1 a 4 | Itens 6 a 10 |
|---|---|
| ![Alerta de temas criticos, parte 1](./docs/prints/telegram_alerta_diario_1de2.png) | ![Alerta de temas criticos, parte 2](./docs/prints/telegram_alerta_diario_2de2.png) |

A mensagem alcança o `LIMIT 10` da consulta e nenhum item repete resumo: PEC `26` (transparência remuneratória e contribuição sobre serviços digitais), PL `6235` (veda aumento de IOF por ato do Executivo), PL `6237`, PL `6238`, PL `6255`, PL `6242`, PLP `345`, PDL `1366` e PDL `1367`. É o contraste direto com o comportamento anterior, em que o alerta saía com quatro dos cinco itens repetindo a mesma frase de trâmite sem mérito.

---

## 7. Como Executar

### Pré-requisitos
- Python 3.11+ e Node.js 18+ (para `npx n8n`)
- Projeto PostgreSQL no Supabase (com extensão `pgvector`)
- Chave da OpenAI API (`OPENAI_API_KEY`) - provedor principal - ou Google Gemini API (`GEMINI_API_KEY`) como alternativa Free Tier
- Conta Brevo (SendinBlue) com domínio remetente verificado para envio de e-mail HTML

### Instalação e Configuração
```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
# Preencha DATABASE_URL, AI_PROVIDER=openai e OPENAI_API_KEY (ou AI_PROVIDER=gemini + GEMINI_API_KEY) no arquivo .env
python src\check_env.py
```

### Testes Automatizados

São `28` testes sobre as duas regras mais delicadas do pipeline.

`tests/test_transform_despesas.py` (`16` testes) cobre a normalização do sinal invertido que a API da Câmara aplica a `valorLiquido` (descoberta 6 acima), incluindo a identidade contábil com glosa, a tolerância de centavos, créditos reais que devem continuar rejeitados, deduplicação e quarentena.

`tests/test_deputados_ativos.py` (`12` testes) cobre `deputados_ativos_do_lote()`, que decide quem fica com `ativo = true` em `dim_deputados`. O foco está nos casos em que a decisão deve ser recusada: lote vazio, `DataFrame` sem a coluna e lote abaixo de `500` registros, além da normalização de ids duplicados e nulos e do cenário de troca de cadeira (o titular sai da lista, o suplente entra).

```powershell
pip install -r requirements-dev.txt
python -m pytest tests -v
```

Para confirmar que a suíte de fato protege as regras, e não apenas acompanha o código, foram feitos dois testes de mutação: trocar a identidade contábil por um `abs()` cego derruba `5` testes de despesas, entre eles o que garante que crédito real continua rejeitado; remover o guarda de lote parcial do flag `ativo` derruba `4` testes de deputados, entre eles os que impedem que uma coleta incompleta marque a Câmara inteira como inativa.

### Execução do Pipeline
```powershell
# 1. Exploracao da API (Onda 1)
python -m src.explore

# 2. Pipeline completo piloto de 7 dias (sem IA caso ainda nao tenha chave configurada)
python -m src.main --step all --days 7 --skip-ai

# 3. Carga oficial de 30 dias (Onda 3)
python -m src.main --step extract --days 30
python -m src.main --step load --days 30

# 4. Piloto obrigatorio de IA com 10 proposicoes e lote incremental (Onda 4)
python -m src.main --step ai --limit 10
python -m src.main --step ai --limit 50
```

---

## 8. Acesso em Modo Somente Leitura e Consultas no Supabase

O Data Warehouse está ativo no projeto Supabase **`radar-legislativo`** (`https://pibefrkcgoplmvkpagda.supabase.co`, região `sa-east-1`), protegido por **Row Level Security (RLS)** com política `leitura_publica_portfolio` (`FOR SELECT TO anon, authenticated USING (true)` nas 5 tabelas do Star Schema, bloqueando qualquer `INSERT`/`UPDATE`/`DELETE` via chave pública).

### Links Diretos em Modo Leitura (API REST Supabase, 1 clique no navegador)

- **Proposições classificadas e resumidas por IA:**
  [Consultar `fato_proposicoes` (Top 10 com IA)](https://pibefrkcgoplmvkpagda.supabase.co/rest/v1/fato_proposicoes?select=id_proposicao,sigla_tipo,numero,ano,tema_ia,similaridade_tema,resumo_executivo,data_apresentacao&tema_ia=not.is.null&resumo_executivo=not.is.null&order=similaridade_tema.desc&limit=10&apikey=sb_publishable_NKXwI7Jt5dln-K7zsF6v8Q_1dq8znhP)
- **Deputados ativos (`513` de `516` linhas):**
  [Consultar `dim_deputados` (ativos, amostra 20)](https://pibefrkcgoplmvkpagda.supabase.co/rest/v1/dim_deputados?select=id_deputado,nome,sigla_partido,sigla_uf,email,ativo&ativo=eq.true&order=nome.asc&limit=20&apikey=sb_publishable_NKXwI7Jt5dln-K7zsF6v8Q_1dq8znhP)
  · [Conferir os `3` inativos](https://pibefrkcgoplmvkpagda.supabase.co/rest/v1/dim_deputados?select=id_deputado,nome,sigla_partido,sigla_uf,ativo,atualizado_em&ativo=eq.false&order=nome.asc&apikey=sb_publishable_NKXwI7Jt5dln-K7zsF6v8Q_1dq8znhP)
- **Partidos (`21` registros):**
  [Consultar `dim_partidos`](https://pibefrkcgoplmvkpagda.supabase.co/rest/v1/dim_partidos?select=id_partido,sigla,nome&order=sigla.asc&apikey=sb_publishable_NKXwI7Jt5dln-K7zsF6v8Q_1dq8znhP)
- **Votações (`2.905` registros):**
  [Consultar `fato_votacoes` (amostra 20)](https://pibefrkcgoplmvkpagda.supabase.co/rest/v1/fato_votacoes?select=id_votacao,id_proposicao,proposicao_objeto,data_votacao,sigla_orgao,aprovacao&order=data_hora_registro.desc&limit=20&apikey=sb_publishable_NKXwI7Jt5dln-K7zsF6v8Q_1dq8znhP)
- **Despesas CEAP válidas (`26.633` registros, `512` deputados):**
  [Consultar `fato_despesas` (amostra 20)](https://pibefrkcgoplmvkpagda.supabase.co/rest/v1/fato_despesas?select=id_despesa,id_deputado,ano,mes,tipo_despesa,nome_fornecedor,valor_liquido&order=valor_liquido.desc&limit=20&apikey=sb_publishable_NKXwI7Jt5dln-K7zsF6v8Q_1dq8znhP)

### Consultas SQL para Validação ou BI (Power BI / Streamlit via Session Pooler `aws-0-sa-east-1.pooler.supabase.com:5432`)

```sql
-- 1. Auditoria de volume por tabela
SELECT 'dim_partidos' AS tabela, COUNT(1) AS total FROM public.dim_partidos
UNION ALL SELECT 'dim_deputados (linhas)', COUNT(1) FROM public.dim_deputados
UNION ALL SELECT 'dim_deputados (ativos)', COUNT(1) FROM public.dim_deputados WHERE ativo
UNION ALL SELECT 'fato_proposicoes', COUNT(1) FROM public.fato_proposicoes
UNION ALL SELECT 'fato_votacoes', COUNT(1) FROM public.fato_votacoes
UNION ALL SELECT 'fato_despesas', COUNT(1) FROM public.fato_despesas
UNION ALL SELECT 'log_execucoes_pipeline', COUNT(1) FROM public.log_execucoes_pipeline;

-- 2. Top proposicoes classificadas em temas criticos com resumo executivo
SELECT id_proposicao
  , sigla_tipo
  , numero
  , ano
  , tema_ia
  , similaridade_tema
  , resumo_executivo
  , data_apresentacao
FROM public.fato_proposicoes
WHERE tema_ia IS NOT NULL
  AND resumo_executivo IS NOT NULL
ORDER BY similaridade_tema DESC
LIMIT 10;

-- 3. Ranking de despesas CEAP por UF e partido
SELECT d.sigla_uf
  , d.sigla_partido
  , COUNT(f.id_despesa) AS qtd_lancamentos
  , ROUND(SUM(f.valor_liquido), 2) AS total_liquido_brl
FROM public.fato_despesas f
JOIN public.dim_deputados d ON d.id_deputado = f.id_deputado
GROUP BY d.sigla_uf
  , d.sigla_partido
ORDER BY total_liquido_brl DESC
LIMIT 15;
```

---

## 9. Automação n8n e Pitch Executivo

- Workflow publicado e exportado (sanitizado) em [n8n/radar_legislativo_workflow.json](./n8n/radar_legislativo_workflow.json) com guia completo em [n8n/README.md](./n8n/README.md). O workflow conta com `16` nós: triggers de agenda (diário 06h e semanal segunda 08h), runner HTTP 8085, consultas Postgres, alertas Telegram e dois relatórios HTML gerados por Code nodes e enviados via Brevo (SendinBlue).
- Runner HTTP local (stdlib) para acionamento pelo n8n: `python -m src.webhook_runner` (`GET /health`, `POST /run-pipeline`). Aceita parâmetros `step`, `days`, `limit`, `skip_ai` e `ai_provider` no body JSON.
- **E-mail HTML executivo:** relatório diário com KPIs do Data Warehouse (proposições, classificações IA, votações, cota CEAP), Termômetro Temático (10 temas por embeddings), cards de proposições prioritárias com resumo executivo e Radar de Votações, enviado pelo Brevo a partir do nó `Gerar HTML relatorio diario` + `Enviar relatorio diario Brevo`.
- Apresentação executiva (6 slides): deck em [docs/pitch_bussola_publica.pptx](./docs/pitch_bussola_publica.pptx) e roteiro em [docs/pitch_bussola_publica.md](./docs/pitch_bussola_publica.md). Cobre problema de negócio, solução técnica, resultados verificáveis, demonstração (prints do banco, do n8n e da entrega ao cliente) e próximos passos.

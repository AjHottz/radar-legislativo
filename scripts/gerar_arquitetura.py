"""Regera docs/arquitetura.png com o estado atual do pipeline.

Executar a partir da raiz do repositorio:

    pip install pillow
    python scripts/gerar_arquitetura.py

Depende apenas de Pillow e das fontes do Windows listadas em FONTES, com
fallback para a fonte padrao do PIL. O diagrama e gerado por codigo de
proposito: numero publicado em imagem envelhece sem aviso, e assim ele
volta a ser reproduzivel junto com o resto do pipeline.
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
DESTINO = RAIZ / "docs" / "arquitetura.png"

L, A = 1900, 1130
FUNDO = (13, 20, 36)
PAINEL = (21, 31, 51)
BORDA = (40, 55, 80)
TXT = (232, 238, 248)
SUAVE = (150, 166, 190)
AZUL = (88, 160, 255)

ACENTOS = [(56, 170, 255), (240, 170, 60), (40, 205, 160),
           (168, 120, 255), (245, 100, 110)]

FONTES = [
    r"C:\Windows\Fonts\segoeuib.ttf",
    r"C:\Windows\Fonts\segoeui.ttf",
    r"C:\Windows\Fonts\consola.ttf",
]


def fonte(caminho, tam):
    try:
        return ImageFont.truetype(caminho, tam)
    except OSError:
        return ImageFont.load_default()


F_TIT = fonte(FONTES[0], 40)
F_SUB = fonte(FONTES[1], 19)
F_SEC = fonte(FONTES[0], 20)
F_CARD_T = fonte(FONTES[0], 25)
F_CARD_R = fonte(FONTES[0], 13)
F_ITEM = fonte(FONTES[1], 16)
F_MONO = fonte(FONTES[2], 14)
F_NUM = fonte(FONTES[0], 38)
F_NUM_L = fonte(FONTES[1], 16)
F_RODAPE = fonte(FONTES[1], 16)

img = Image.new("RGB", (L, A), FUNDO)
d = ImageDraw.Draw(img)


def caixa(x0, y0, x1, y1, topo=None, raio=12, fundo=PAINEL, borda=BORDA):
    d.rounded_rectangle([x0, y0, x1, y1], raio, fill=fundo, outline=borda, width=1)
    if topo:
        d.rounded_rectangle([x0, y0, x1, y0 + 5], 3, fill=topo)


def quebrar(texto, f, largura):
    linhas, atual = [], ""
    for p in texto.split():
        teste = f"{atual} {p}".strip()
        if d.textlength(teste, font=f) <= largura:
            atual = teste
        else:
            if atual:
                linhas.append(atual)
            atual = p
    if atual:
        linhas.append(atual)
    return linhas


# Cabecalho
d.text((56, 44), "Radar Legislativo (Bússola Pública)", font=F_TIT, fill=TXT)
d.text((58, 96),
       "Arquitetura ponta a ponta: engenharia de dados, star schema na nuvem, "
       "IA aplicada e orquestração autônoma",
       font=F_SUB, fill=SUAVE)
stack = "Supabase PostgreSQL 17 + pgvector  |  OpenAI  |  n8n 2.49.7"
w = d.textlength(stack, font=F_SUB)
d.rounded_rectangle([L - 72 - w - 28, 52, L - 56, 96], 10,
                    fill=(24, 44, 76), outline=(50, 90, 150))
d.text((L - 72 - w - 14, 64), stack, font=F_SUB, fill=AZUL)
d.line([56, 128, L - 56, 128], fill=BORDA, width=1)

# Secao 1
d.text((56, 158), "1. FLUXO DO PIPELINE DE DADOS E ORQUESTRAÇÃO", font=F_SEC, fill=AZUL)

CAMADAS = [
    ("CAMADA 1 · FONTE & COLETA", "API Câmara v2", [
        "5 endpoints: partidos, deputados,",
        ">proposições, votações, despesas",
        "Paginação completa via link next",
        "Janela fatiada por dia: a API trunca",
        ">qualquer consulta em 2.000 registros",
        "Backoff 429/5xx + JSON bruto salvo",
    ], "src/extract.py"),
    ("CAMADA 2 · QUALIDADE PANDAS", "Transform & QA", [
        "Normalização pd.json_normalize",
        "Deduplicação por chave única",
        "Sinal de valorLiquido normalizado",
        ">após validar a identidade contábil",
        "Créditos reais em quarentena",
        "Preserva emendas com ano = 0",
    ], "src/transform.py"),
    ("CAMADA 3 · DATA WAREHOUSE", "Supabase + pgvector", [
        "Star Schema em PostgreSQL 17",
        "Carga idempotente ON CONFLICT",
        "RLS com leitura pública auditável",
        "Auditoria em log_execucoes_pipeline",
        "Tokens e custo gravados por execução",
    ], "src/load.py | sql/01_schema_star.sql"),
    ("CAMADA 4 · IA GENERATIVA", "OpenAI + Cosseno", [
        "text-embedding-3-small (1536d)",
        "Cache dos 10 temas oficiais",
        "Resumo executivo: gpt-4o-mini",
        "Incremental (WHERE tema_ia IS NULL)",
        "Workers paralelos por partição de id",
    ], "src/ai_enrichment.py"),
    ("CAMADA 5 · AUTOMAÇÃO", "n8n + E-mail + Telegram", [
        "Cron 06h00 -> Runner HTTP 8085",
        "Gate de dia útil barra o fim de semana",
        "Cron Seg 08h00 -> Top 5 da semana",
        "Regra única: Telegram = e-mail",
        "Boletim HTML (Brevo) + Telegram",
    ], "n8n/radar_legislativo_workflow.json"),
]

x, y0, y1 = 56, 196, 560
larg = (L - 112 - 4 * 18) // 5
for i, (rotulo, titulo, itens, arq) in enumerate(CAMADAS):
    cx = x + i * (larg + 18)
    caixa(cx, y0, cx + larg, y1, topo=ACENTOS[i])
    d.text((cx + 20, y0 + 26), rotulo, font=F_CARD_R, fill=SUAVE)
    d.text((cx + 20, y0 + 50), titulo, font=F_CARD_T, fill=TXT)
    ty = y0 + 92
    for it in itens:
        # Linha iniciada com espaco e continuacao da anterior: sem marcador.
        continuacao = it.startswith(">")
        for k, ln in enumerate(quebrar(it.lstrip(">").strip(), F_ITEM, larg - 52)):
            if k == 0 and not continuacao:
                d.ellipse([cx + 20, ty + 7, cx + 25, ty + 12], fill=ACENTOS[i])
            d.text((cx + 34, ty), ln, font=F_ITEM, fill=(196, 208, 226))
            ty += 24
        ty += 4
    cy = y1 - 54
    d.rounded_rectangle([cx + 16, cy, cx + larg - 16, y1 - 16], 7,
                        fill=(16, 24, 42), outline=BORDA)
    for j, ln in enumerate(quebrar(arq, F_MONO, larg - 52)[:2]):
        d.text((cx + 28, cy + 9 + j * 17), ln, font=F_MONO, fill=(130, 190, 240))

# Secao 2
d.text((56, 598), "2. MODELO DIMENSIONAL (STAR SCHEMA) E GOVERNANÇA", font=F_SEC, fill=AZUL)

TABELAS = [
    ("dim_partidos", "DIM", ["PK id_partido", "sigla, nome", "uri, atualizado_em"]),
    ("dim_deputados", "DIM", ["PK id_deputado", "nome, id_partido",
                              "sigla_partido, sigla_uf", "email, url_foto",
                              "ativo (513 de 516)"]),
    ("fato_proposicoes", "FATO", ["PK id_proposicao", "sigla_tipo, numero, ano",
                                  "tema_ia, similaridade_tema", "resumo_executivo",
                                  "embedding VECTOR(1536)"]),
    ("fato_votacoes", "FATO", ["PK id_votacao", "id_proposicao (idx)",
                               "data_votacao, orgao", "descricao, aprovacao"]),
    ("fato_despesas", "FATO", ["PK id_despesa", "FK id_deputado",
                               "cod_documento, parcela", "valor_liquido (>=0)",
                               "sinal_corrigido"]),
    ("log_execucoes", "GOV", ["PK id_execucao", "etapa, status",
                              "lidos, rejeitados, load", "tokens_ia, custo_usd"]),
]

y0, y1 = 636, 860
larg = (L - 112 - 5 * 16) // 6
for i, (nome, tipo, cols) in enumerate(TABELAS):
    cx = 56 + i * (larg + 16)
    caixa(cx, y0, cx + larg, y1)
    d.text((cx + 18, y0 + 20), nome, font=fonte(FONTES[0], 18), fill=TXT)
    cor = {"DIM": (56, 130, 230), "FATO": (36, 160, 120), "GOV": (140, 100, 220)}[tipo]
    tw = d.textlength(tipo, font=F_CARD_R)
    d.rounded_rectangle([cx + larg - tw - 34, y0 + 20, cx + larg - 14, y0 + 40], 5, fill=cor)
    d.text((cx + larg - tw - 24, y0 + 23), tipo, font=F_CARD_R, fill=(255, 255, 255))
    ty = y0 + 58
    for c in cols:
        destaque = (c.startswith("PK") or c.startswith("FK") or "VECTOR" in c
                    or "sinal" in c or c.startswith("ativo"))
        d.text((cx + 18, ty), c, font=F_MONO,
               fill=(240, 190, 90) if destaque else (176, 190, 212))
        ty += 22

# Numeros
NUMEROS = [
    ("11.664", "Proposições (46 dias, 100% com IA)"),
    ("2.905", "Votações registradas"),
    ("26.633", "Despesas de cota (512 deputados)"),
    ("R$ 44,24 mi", "Cota parlamentar auditada"),
    ("US$ 0,72", "Custo de IA medido (4,1 mi tokens)"),
]
y0, y1 = 900, 1018
larg = (L - 112 - 4 * 16) // 5
for i, (num, rot) in enumerate(NUMEROS):
    cx = 56 + i * (larg + 16)
    caixa(cx, y0, cx + larg, y1)
    d.text((cx + 22, y0 + 22), num, font=F_NUM, fill=AZUL)
    for j, ln in enumerate(quebrar(rot, F_NUM_L, larg - 44)[:2]):
        d.text((cx + 22, y0 + 72 + j * 20), ln, font=F_NUM_L, fill=SUAVE)

d.line([56, 1052, L - 56, 1052], fill=BORDA, width=1)
d.text((56, 1072),
       "Pós-Graduação e MBA em Engenharia de Dados e IA (Xperiun) · Projeto Integrador T02",
       font=F_RODAPE, fill=SUAVE)
repo = "Repositório: github.com/AjHottz/radar-legislativo"
d.text((L - 56 - d.textlength(repo, font=F_RODAPE), 1072), repo, font=F_RODAPE, fill=SUAVE)

img.save(DESTINO, "PNG", optimize=True)
print(f"Gerado: {DESTINO} ({DESTINO.stat().st_size / 1024:.0f} KB, {L}x{A})")

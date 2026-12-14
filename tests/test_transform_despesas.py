"""Testes da normalizacao de sinal da cota parlamentar (CEAP).

Por que estes testes existem
----------------------------
A API da Camara publica a maioria dos reembolsos de CEAP com `valorLiquido`
invertido: `valorDocumento` vem positivo e `valorLiquido` vem com o mesmo
modulo, porem negativo. Em 12/12/2026 esse defeito foi diagnosticado e
corrigido: antes da correcao, `fato_despesas` tinha `1.888` linhas; depois,
`26.633`. O descarte ingenuo dos negativos eliminava `98,5%` da base.

A correcao nao e um `abs()` indiscriminado. Ela so inverte o sinal quando a
identidade contabil se confirma:

    |valorLiquido| == valorDocumento - valorGlosa

Essa condicao e o coracao da regra, e e exatamente o tipo de linha que uma
refatoracao distraida simplifica para `abs()` sem que nada acuse. Os testes
abaixo travam o comportamento nos dois sentidos: o que deve ser normalizado e,
mais importante, o que NAO deve.

Rodar: `.venv/Scripts/python.exe -m pytest tests/ -v`
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from src.transform import transform_despesas


DEPUTADO_VALIDO = 220593
IDS_VALIDOS = {DEPUTADO_VALIDO}


def despesa(**campos: Any) -> dict[str, Any]:
    """Monta um registro no formato cru da API da Camara.

    Os nomes de campo sao os da API (camelCase), nao os da tabela: e isso que
    a funcao sob teste recebe de verdade.
    """
    base = {
        "idDeputado": DEPUTADO_VALIDO
        , "ano": 2026
        , "mes": 11
        , "tipoDespesa": "COMBUSTIVEIS E LUBRIFICANTES."
        , "tipoDocumento": "Nota Fiscal"
        , "codDocumento": "7800001"
        , "numDocumento": "NF-001"
        , "dataDocumento": "2026-11-10"
        , "nomeFornecedor": "POSTO EXEMPLO LTDA"
        , "cnpjCpfFornecedor": "00000000000191"
        , "valorDocumento": 1000.00
        , "valorLiquido": 1000.00
        , "valorGlosa": 0.0
        , "parcela": 0
        , "urlDocumento": "https://www.camara.leg.br/exemplo.pdf"
    }
    base.update(campos)
    return base


def transformar(registros: list[dict[str, Any]], ids=IDS_VALIDOS):
    return transform_despesas(registros, ids, quarantine_path=None)


# --------------------------------------------------------------- normalizacao


def test_sinal_invertido_sem_glosa_e_normalizado():
    """O caso dominante na base real: liquido negativo igual ao documento."""
    df, stats = transformar([despesa(valorDocumento=1000.00, valorLiquido=-1000.00)])

    assert stats["validos"] == 1
    assert stats["sinais_normalizados"] == 1
    assert stats["rejeitados"] == 0
    assert df.loc[0, "valor_liquido"] == pytest.approx(1000.00)
    assert bool(df.loc[0, "sinal_corrigido"]) is True


def test_sinal_invertido_com_glosa_usa_a_identidade_contabil():
    """Com glosa, o modulo do liquido tem de bater com documento menos glosa."""
    df, stats = transformar(
        [despesa(valorDocumento=1000.00, valorGlosa=150.00, valorLiquido=-850.00)]
    )

    assert stats["sinais_normalizados"] == 1
    assert df.loc[0, "valor_liquido"] == pytest.approx(850.00)
    assert df.loc[0, "valor_glosa"] == pytest.approx(150.00)


def test_registro_positivo_nao_e_marcado_como_corrigido():
    """Despesa que ja vem correta passa intacta e sem marca de auditoria."""
    df, stats = transformar([despesa(valorDocumento=1000.00, valorLiquido=1000.00)])

    assert stats["sinais_normalizados"] == 0
    assert df.loc[0, "valor_liquido"] == pytest.approx(1000.00)
    assert bool(df.loc[0, "sinal_corrigido"]) is False


# ------------------------------------------------------- o que NAO normalizar


def test_credito_real_continua_rejeitado():
    """`valorDocumento` negativo e estorno de verdade, nao defeito de sinal.

    Foram 4 casos assim em 8.068 negativos na carga real. Se a regra virasse
    um `abs()` cego, eles entrariam na base como se fossem gasto.
    """
    df, stats = transformar([despesa(valorDocumento=-500.00, valorLiquido=-500.00)])

    assert stats["sinais_normalizados"] == 0
    assert stats["validos"] == 0
    assert stats["rejeitados_negativos"] == 1
    assert df.empty


def test_negativo_que_viola_a_identidade_e_rejeitado_em_vez_de_invertido():
    """Guarda principal contra a simplificacao para `abs()`.

    `valorLiquido` negativo cujo modulo NAO bate com `documento - glosa` e dado
    inconsistente: a origem e desconhecida. Inverter o sinal aqui inventaria um
    valor. O comportamento correto e rejeitar.
    """
    df, stats = transformar(
        [despesa(valorDocumento=1000.00, valorGlosa=0.0, valorLiquido=-250.00)]
    )

    assert stats["sinais_normalizados"] == 0
    assert stats["validos"] == 0
    assert stats["rejeitados_negativos"] == 1


@pytest.mark.parametrize(
    "liquido, deve_normalizar, caso"
    , [
        (-1000.000, True, "diferenca zero")
        , (-999.995, True, "diferenca de 0,005, dentro da tolerancia")
        , (-999.980, False, "diferenca de 0,02, fora da tolerancia")
        , (-990.000, False, "diferenca de 10,00")
    ]
)
def test_tolerancia_de_centavos_da_identidade(liquido, deve_normalizar, caso):
    """A tolerancia de R$ 0,01 absorve arredondamento, nao divergencia real."""
    _, stats = transformar([despesa(valorDocumento=1000.00, valorLiquido=liquido)])

    assert stats["sinais_normalizados"] == (1 if deve_normalizar else 0), caso
    assert stats["validos"] == (1 if deve_normalizar else 0), caso


# ------------------------------------------------- contrato de saida e demais


def test_sinal_corrigido_chega_ate_o_dataframe_final():
    """A coluna precisa sobreviver a selecao `df[cols]` para chegar ao banco.

    Ela ja foi perdida uma vez exatamente ai: a normalizacao rodava, o log
    reportava o numero certo, e a marca de auditoria nunca era persistida.
    """
    df, _ = transformar(
        [
            despesa(codDocumento="A1", valorDocumento=1000.00, valorLiquido=-1000.00)
            , despesa(codDocumento="A2", valorDocumento=200.00, valorLiquido=200.00)
        ]
    )

    assert "sinal_corrigido" in df.columns
    assert df.sort_values("cod_documento")["sinal_corrigido"].tolist() == [True, False]


def test_despesa_de_deputado_desconhecido_e_rejeitada():
    """Integridade referencial com `dim_deputados` antes de chegar ao banco."""
    _, stats = transformar([despesa(idDeputado=999999)], ids={DEPUTADO_VALIDO})

    assert stats["validos"] == 0
    assert stats["rejeitados"] == 1


def test_duplicata_exata_e_removida():
    """Carga idempotente: reprocessar o mesmo dia nao pode duplicar linha."""
    registro = despesa(codDocumento="B1", numDocumento="NF-9", parcela=0)
    df, stats = transformar([registro, dict(registro)])

    assert stats["deduplicados"] == 1
    assert stats["validos"] == 1
    assert len(df) == 1


def test_mes_fora_do_intervalo_e_rejeitado():
    _, stats = transformar([despesa(mes=13)])

    assert stats["validos"] == 0
    assert stats["rejeitados"] == 1


def test_lista_vazia_devolve_contrato_completo():
    """O relatorio de QA le essas chaves; faltar uma quebra o pipeline."""
    df, stats = transformar([])

    assert df.empty
    for chave in ("lidos", "rejeitados_negativos", "rejeitados", "deduplicados", "validos"):
        assert chave in stats, chave


def test_quarentena_registra_os_rejeitados(tmp_path):
    """Negativo descartado precisa deixar rastro auditavel em disco."""
    destino = tmp_path / "quarentena.json"
    transform_despesas(
        [despesa(valorDocumento=-500.00, valorLiquido=-500.00)]
        , IDS_VALIDOS
        , quarantine_path=destino
    )

    assert destino.exists()
    amostra = json.loads(destino.read_text(encoding="utf-8"))
    assert len(amostra) == 1
    assert amostra[0]["valor_documento"] == -500.00


# ------------------------------------------------------- cenario representativo


def test_lote_misto_reproduz_a_proporcao_da_base_real():
    """Lote com as quatro situacoes juntas, como chega da API de verdade."""
    registros = [
        despesa(codDocumento=f"INV{i}", valorDocumento=100.00, valorLiquido=-100.00)
        for i in range(8)
    ]
    registros.append(
        despesa(codDocumento="CRED", valorDocumento=-50.00, valorLiquido=-50.00)
    )
    registros.append(
        despesa(codDocumento="OK", valorDocumento=70.00, valorLiquido=70.00)
    )
    registros.append(
        despesa(codDocumento="RUIM", valorDocumento=100.00, valorLiquido=-33.00)
    )

    df, stats = transformar(registros)

    assert stats["lidos"] == 11
    assert stats["sinais_normalizados"] == 8
    assert stats["validos"] == 9           # 8 normalizadas + 1 ja correta
    assert stats["rejeitados_negativos"] == 2  # credito real + inconsistente
    assert (df["valor_liquido"] >= 0).all()
    assert df["sinal_corrigido"].sum() == 8

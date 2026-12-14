"""Testes da regra que mantem `dim_deputados.ativo` (Data Challenge Fase 1).

A dimensao cobre um periodo e nunca apaga linha, porque `fato_despesas`
referencia `id_deputado` por chave estrangeira. Quem sai da cadeira deixa de
ser ativo, e a lista de ativos e o proprio lote devolvido pela API
`/deputados`, que so traz parlamentares em exercicio.
"""

from __future__ import annotations

import pandas as pd
import pytest

from src.load import (
    CADEIRAS_CAMARA
    , MINIMO_PARA_DESATIVAR
    , deputados_ativos_do_lote
)


def lote(quantidade: int, primeiro_id: int = 1000) -> pd.DataFrame:
    """Monta um lote de dim_deputados com a quantidade pedida de ids distintos."""
    return pd.DataFrame(
        {
            "id_deputado": list(range(primeiro_id, primeiro_id + quantidade))
            , "nome": [f"Deputado {i}" for i in range(quantidade)]
        }
    )


def test_lote_completo_devolve_todos_os_ids():
    """Lote com as 513 cadeiras: todos entram como ativos."""
    ids = deputados_ativos_do_lote(lote(CADEIRAS_CAMARA))
    assert ids is not None
    assert len(ids) == CADEIRAS_CAMARA
    assert all(isinstance(valor, int) for valor in ids)


def test_lote_vazio_preserva_o_flag():
    """Carga sem a entidade deputados nao pode desativar a Camara inteira."""
    assert deputados_ativos_do_lote(pd.DataFrame()) is None


def test_dataframe_sem_a_coluna_preserva_o_flag():
    """DataFrame malformado nao autoriza decisao sobre o flag."""
    assert deputados_ativos_do_lote(pd.DataFrame({"nome": ["Fulano"]})) is None


def test_lote_parcial_preserva_o_flag():
    """Paginacao incompleta nao e renovacao de mandato."""
    assert deputados_ativos_do_lote(lote(MINIMO_PARA_DESATIVAR - 1)) is None


def test_lote_no_limite_minimo_e_aceito():
    """O limite e inclusivo: exatamente 500 ja autoriza a sincronizacao."""
    ids = deputados_ativos_do_lote(lote(MINIMO_PARA_DESATIVAR))
    assert ids is not None
    assert len(ids) == MINIMO_PARA_DESATIVAR


def test_minimo_fica_abaixo_das_cadeiras():
    """O guarda precisa deixar margem para cadeira vaga sem travar a carga."""
    assert MINIMO_PARA_DESATIVAR < CADEIRAS_CAMARA


def test_ids_duplicados_e_nulos_sao_normalizados():
    """Ids repetidos nao inflam a contagem e nulo nao vira id."""
    bruto = lote(MINIMO_PARA_DESATIVAR)
    duplicado = pd.concat([bruto, bruto.head(10)], ignore_index=True)
    duplicado.loc[len(duplicado)] = {"id_deputado": None, "nome": "Sem id"}
    ids = deputados_ativos_do_lote(duplicado)
    assert ids is not None
    assert len(ids) == MINIMO_PARA_DESATIVAR
    assert len(set(ids)) == len(ids)


def test_quem_saiu_fica_de_fora_da_lista():
    """O lote novo nao inclui quem a API parou de devolver."""
    anterior = lote(CADEIRAS_CAMARA)
    saiu = int(anterior["id_deputado"].iloc[0])
    atual = anterior.iloc[1:].copy()
    atual.loc[len(anterior)] = {"id_deputado": 999_999, "nome": "Suplente que assumiu"}
    ids = deputados_ativos_do_lote(atual)
    assert ids is not None
    assert saiu not in ids
    assert 999_999 in ids
    assert len(ids) == CADEIRAS_CAMARA


@pytest.mark.parametrize("quantidade", [0, 1, 250, 499])
def test_qualquer_lote_curto_preserva_o_flag(quantidade: int):
    """Varre a faixa abaixo do minimo: nenhuma desativacao e autorizada."""
    assert deputados_ativos_do_lote(lote(quantidade)) is None

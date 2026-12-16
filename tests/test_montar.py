"""Montagem das tabelas: cadastro único, IDs duplicados e alturas de outras fontes."""
import pytest


def com_jogador(base, jid, nome, ano=2016, time_id=1, **cadastro):
    """Acrescenta um jogador inventado e uma linha de elenco dele."""
    base.jogadores.append(base.jogador(jid, nome, **cadastro))
    base.elencos.append(base.elenco(ano, time_id, jid))


def jogador(t, jid):
    return next(j for j in t["jogadores"] if j[0] == jid)


def elencos_de(t, jid):
    return [e for e in t["elencos"] if e[2] == jid]


# ---------- limpeza de texto e números ----------

def test_texto_apara_espacos_e_vazio_vira_none(pa):
    assert pa.texto("Jogador 21 ") == "Jogador 21"
    assert pa.texto("\xa0Jogador 21\xa0") == "Jogador 21"  # espaço não separável, comum em HTML
    assert pa.texto("   ") is None
    assert pa.numero("", int) is None
    assert pa.numero(" 7 ", int) == 7
    assert pa.numero("1.80", float) == 1.8


def test_base_minima_vira_as_cinco_tabelas(base, pa):
    t = base.montar()
    assert {nome: len(linhas) for nome, linhas in t.items()} == {
        "estados": 27, "elencos": 200, "jogadores": 20, "clubes": 20, "classificacao": 200}
    assert jogador(t, 1001) == (1001, "Jogador 01", "Defensor", 1.8, "espn", "Brasil")
    assert t["elencos"][0] == (2016, 1, 1001, 1, 0, "elenco_brasileirao")
    assert t["clubes"][0] == (1, "Clube 01", base.clubes[1][1], "Cidade 01", "E01")
    # cada tupla segue a ordem de colunas do ESQUEMA, que também define CSV, SQLite e app
    for nome, linhas in t.items():
        assert {len(l) for l in linhas} == {len(pa.ESQUEMA[nome]["colunas"])}, nome


def test_vazios_viram_none_e_nomes_sao_aparados(base):
    com_jogador(base, 3001, "Jogador 21 ", altura="", nacionalidade="")
    t = base.montar()
    assert jogador(t, 3001) == (3001, "Jogador 21", "Defensor", None, None, None)
    assert elencos_de(t, 3001) == [(2016, 1, 3001, None, 0, "elenco_brasileirao")]


def test_cadastro_diferente_entre_tabelas_para(base):
    base.elencos[0]["posicao"] = "Atacante"
    with pytest.raises(AssertionError, match="atributo diferente entre tabelas: 1001"):
        base.montar()


def test_clube_com_dois_nomes_para(base):
    base.elencos[0]["time_nome"] = "Outro nome"
    with pytest.raises(AssertionError, match="clube com dois nomes"):
        base.montar()


def test_sede_faltando_para(base):
    base.sedes.pop()
    with pytest.raises(AssertionError, match="clubes_sede.csv não tem exatamente os clubes da base"):
        base.montar()


# ---------- classificação a partir da ordem de links.csv ----------

def test_classificacao_segue_a_ordem_de_links(base, pa):
    t = base.montar()
    slug = {i: s for i, (_, s) in base.clubes.items()}
    primeiros = {ano: slug[tid] for ano, tid, pos in t["classificacao"] if pos == 1}
    assert primeiros == pa.CAMPEOES
    assert sorted(pos for ano, _, pos in t["classificacao"] if ano == 2020) == list(range(1, 21))


def test_campeao_fora_da_primeira_posicao_para(base):
    base.links[0], base.links[1] = base.links[1], base.links[0]
    with pytest.raises(AssertionError, match="2016: 1º colocado"):
        base.montar()


def test_temporada_com_19_clubes_para(base):
    base.links.pop(5)
    with pytest.raises(AssertionError, match="2016: 19 clubes"):
        base.montar()


def test_temporada_sem_campeao_conhecido_para_com_mensagem(base):
    # a página diz que 2026 foi coletada; se ela vier em links.csv, antes saía um KeyError: 2026
    base.links += [dict(l, temporada=2026) for l in base.links if l["temporada"] == 2025]
    with pytest.raises(AssertionError, match="links.csv: 2026 está fora de CAMPEOES"):
        base.montar()


# ---------- IDs duplicados da ESPN (a mesma pessoa em dois cadastros) ----------

def test_unificacao_leva_os_elencos_para_o_id_que_fica(base):
    com_jogador(base, 2001, "Jogador 01", time_id=2, posicao="Atacante", altura="", nacionalidade="")
    base.unificados.append({"jogador_id": 2001, "jogador_id_fica": 1001})
    t = base.montar()
    assert 2001 not in {j[0] for j in t["jogadores"]}
    assert jogador(t, 1001) == (1001, "Jogador 01", "Defensor", 1.8, "espn", "Brasil")
    assert {(e[0], e[1]) for e in elencos_de(t, 1001) if e[0] == 2016} == {(2016, 1), (2016, 2)}
    assert not elencos_de(t, 2001)


def test_unificacao_recalcula_multi_clube(base):
    com_jogador(base, 2001, "Jogador 01", time_id=2)
    base.unificados.append({"jogador_id": 2001, "jogador_id_fica": 1001})
    t = base.montar()
    multi = {(e[0], e[1]): e[4] for e in elencos_de(t, 1001)}
    assert multi[(2016, 1)] == multi[(2016, 2)] == 1
    assert multi[(2017, 1)] == 0


def test_unificacao_exige_o_mesmo_nome(base):
    com_jogador(base, 2001, "Outro jogador", time_id=2)
    base.unificados.append({"jogador_id": 2001, "jogador_id_fica": 1001})
    with pytest.raises(AssertionError, match="nomes diferentes em 2001 e 1001"):
        base.montar()


def test_unificacao_recusa_id_que_fica_tambem_marcado_como_duplicado(base):
    com_jogador(base, 2001, "Jogador 01", time_id=2)
    base.unificados += [{"jogador_id": 2001, "jogador_id_fica": 1001},
                        {"jogador_id": 1001, "jogador_id_fica": 1002}]
    with pytest.raises(AssertionError, match="1001 também está marcado como duplicado"):
        base.montar()


def test_unificacao_recusa_id_fora_da_base(base):
    base.unificados.append({"jogador_id": 9999, "jogador_id_fica": 1001})
    with pytest.raises(AssertionError, match="9999 ou 1001 não está na base"):
        base.montar()


def test_unificacao_recusa_o_mesmo_id_com_dois_destinos(base):
    com_jogador(base, 2001, "Jogador 01", time_id=2)
    com_jogador(base, 3001, "Jogador 01", ano=2017, time_id=3)
    base.unificados += [{"jogador_id": 2001, "jogador_id_fica": 1001},
                        {"jogador_id": 2001, "jogador_id_fica": 3001}]
    with pytest.raises(AssertionError, match="2001 aparece com 1001 e com 3001"):
        base.montar()


def test_unificacao_aceita_a_mesma_linha_repetida(base):
    com_jogador(base, 2001, "Jogador 01", time_id=2)
    base.unificados += [{"jogador_id": 2001, "jogador_id_fica": 1001}] * 2
    assert 2001 not in {j[0] for j in base.montar()["jogadores"]}


@pytest.mark.parametrize("camisa", ["", 5])
def test_unificacao_no_mesmo_elenco_para_com_mensagem(base, camisa):
    # a mesma pessoa duas vezes na mesma página: sem camisa, o sorted quebrava com TypeError
    base.jogadores.append(base.jogador(2001, "Jogador 01"))
    base.elencos.append(base.elenco(2016, 1, 2001, camisa=camisa))
    base.unificados.append({"jogador_id": 2001, "jogador_id_fica": 1001})
    with pytest.raises(AssertionError, match=r"duas vezes no mesmo elenco.*\(2016, 1, 1001\)"):
        base.montar()


def test_homonimos_sem_unificacao_continuam_separados(base):
    # o caso Jordan: mesmo nome, mesma temporada, cadastros diferentes; só ids_unificados.csv junta IDs
    com_jogador(base, 3001, "Jogador 01", ano=2021, time_id=3, posicao="Atacante")
    t = base.montar()
    assert {j[0] for j in t["jogadores"] if j[1] == "Jogador 01"} == {1001, 3001}
    assert elencos_de(t, 3001) == [(2021, 3, 3001, None, 0, "elenco_brasileirao")]
    assert {e[4] for e in elencos_de(t, 1001)} == {0}


# ---------- alturas de outras fontes ----------

def altura_extra(jid, altura, fonte="wikidata", referencia="https://example.org/ficha"):
    return {"jogador_id": jid, "altura_m": altura, "fonte": fonte, "referencia": referencia}


@pytest.mark.parametrize("altura, esperado", [("1.90", 1.9), ("1.50", 1.5), ("2.10", 2.1), (" 1.77 ", 1.77)])
def test_altura_de_outra_fonte_preenche_o_vazio(base, altura, esperado):
    com_jogador(base, 3001, "Jogador 21", altura="")
    base.alturas.append(altura_extra(3001, altura))
    assert jogador(base.montar(), 3001)[3:5] == (esperado, "wikidata")


def test_altura_de_outra_fonte_nao_troca_a_da_espn(base):
    base.alturas.append(altura_extra(1001, "1.90"))
    with pytest.raises(AssertionError, match="a ESPN já informa a altura de 1001"):
        base.montar()


@pytest.mark.parametrize("altura", ["190", "1.49", "2.11"])
def test_altura_fora_da_faixa_para(base, altura):
    # "190" é o erro típico de digitar em centímetros
    com_jogador(base, 3001, "Jogador 21", altura="")
    base.alturas.append(altura_extra(3001, altura))
    with pytest.raises(AssertionError, match="altura fora do esperado para 3001"):
        base.montar()


def test_altura_com_virgula_para_em_vez_de_virar_outro_numero(base):
    com_jogador(base, 3001, "Jogador 21", altura="")
    base.alturas.append(altura_extra(3001, "1,90"))
    with pytest.raises(ValueError):
        base.montar()


@pytest.mark.parametrize("campos", [{"fonte": ""}, {"referencia": " "}])
def test_altura_sem_fonte_ou_referencia_para(base, campos):
    com_jogador(base, 3001, "Jogador 21", altura="")
    base.alturas.append(altura_extra(3001, "1.90") | campos)
    with pytest.raises(AssertionError, match="3001 sem fonte ou referência"):
        base.montar()


def test_altura_repetida_em_alturas_csv_para_com_a_mensagem_certa(base):
    # antes, a segunda linha dizia "a ESPN já informa a altura", mas a altura veio do próprio arquivo
    com_jogador(base, 3001, "Jogador 21", altura="")
    base.alturas += [altura_extra(3001, "1.90"), altura_extra(3001, "1.88")]
    with pytest.raises(AssertionError, match="alturas.csv: 3001 aparece mais de uma vez"):
        base.montar()


def test_altura_de_id_unificado_para(base):
    com_jogador(base, 2001, "Jogador 01", time_id=2, altura="")
    base.unificados.append({"jogador_id": 2001, "jogador_id_fica": 1001})
    base.alturas.append(altura_extra(2001, "1.90"))
    with pytest.raises(AssertionError, match="2001 foi unificado; use o ID 1001"):
        base.montar()


def test_altura_de_jogador_fora_da_base_para(base):
    base.alturas.append(altura_extra(9999, "1.90"))
    with pytest.raises(AssertionError, match="jogador 9999 não está na base"):
        base.montar()

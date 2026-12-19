"""Conferências finais e gravação em CSV, SQLite e JavaScript."""
import csv
import json
import shutil
import sqlite3
import subprocess
import sys

import pytest

from conftest import RAIZ, SCRIPT


# ---------- conferir ----------

def test_conferir_aceita_a_base_sintetica(base, pa):
    pa.conferir(base.montar())


def test_conferir_acusa_chave_repetida(base, pa):
    t = base.montar()
    t["jogadores"].append(t["jogadores"][0])
    with pytest.raises(AssertionError, match="jogadores: chave repetida"):
        pa.conferir(t)


def test_conferir_acusa_jogador_sem_elenco(base, pa):
    base.jogadores.append(base.jogador(3001, "Jogador 21"))
    with pytest.raises(AssertionError, match="elencos e jogadores não batem"):
        pa.conferir(base.montar())


def test_conferir_acusa_temporada_faltando(base, pa):
    base.links = [l for l in base.links if l["temporada"] != 2025]
    base.elencos = [e for e in base.elencos if e["temporada"] != 2025]
    with pytest.raises(AssertionError):
        pa.conferir(base.montar())


def test_conferir_acusa_classificacao_sem_elenco(base, pa):
    # o clube 20 continua na base em outros anos, mas some do elenco de 2016
    base.elencos = [e for e in base.elencos if (e["temporada"], e["time_id"]) != (2016, 20)]
    with pytest.raises(AssertionError, match="classificação e elencos não batem"):
        pa.conferir(base.montar())


def test_conferir_acusa_uf_que_nao_existe(base, pa):
    base.sedes[0]["uf"] = "XX"
    with pytest.raises(AssertionError, match="clube com UF que não existe"):
        pa.conferir(base.montar())


def test_conferir_exige_as_27_ufs(base, pa):
    base.estados.pop()
    with pytest.raises(AssertionError, match="estados: são 27 UFs"):
        pa.conferir(base.montar())


# ---------- gravação ----------

@pytest.fixture
def tabelas(base):
    base.jogadores.append(base.jogador(3001, "Jogador 21", altura="", nacionalidade=""))
    base.elencos.append(base.elenco(2016, 1, 3001))
    return base.montar()


def test_gravar_csv_tem_bom_cabecalho_do_esquema_e_vazio_no_lugar_de_null(tabelas, pa, tmp_path):
    pa.gravar_csv(tabelas, tmp_path)
    for nome, info in pa.ESQUEMA.items():
        bruto = (tmp_path / f"{nome}.csv").read_bytes()
        assert bruto.startswith(b"\xef\xbb\xbf"), nome
        with open(tmp_path / f"{nome}.csv", encoding="utf-8-sig", newline="") as f:
            linhas = list(csv.reader(f))
        assert linhas[0] == [c for c, _, _ in info["colunas"]]
        assert len(linhas) - 1 == len(tabelas[nome])
    with open(tmp_path / "jogadores.csv", encoding="utf-8-sig", newline="") as f:
        sem_altura = next(r for r in csv.DictReader(f) if r["jogador_id"] == "3001")
    assert (sem_altura["altura_m"], sem_altura["fonte_altura"], sem_altura["nacionalidade"]) == ("", "", "")


def test_gravar_sqlite_declara_chaves_e_guarda_null(tabelas, pa, tmp_path):
    caminho = tmp_path / "futebol.sqlite"
    pa.gravar_sqlite(tabelas, str(caminho))
    with sqlite3.connect(caminho) as con:
        for nome, linhas in tabelas.items():
            assert con.execute(f"SELECT COUNT(*) FROM {nome}").fetchone()[0] == len(linhas)
        pk = [r[1] for r in sorted(con.execute("PRAGMA table_info(elencos)"), key=lambda r: r[5]) if r[5]]
        assert pk == ["temporada", "time_id", "jogador_id"]
        fks = {(r[2], r[3]) for r in con.execute("PRAGMA foreign_key_list(elencos)")}
        assert fks == {("clubes", "time_id"), ("jogadores", "jogador_id")}
        tipos = {r[1]: r[2] for r in con.execute("PRAGMA table_info(jogadores)")}
        assert tipos["altura_m"] == "REAL" and tipos["jogador_nome"] == "TEXT"
        assert con.execute("SELECT altura_m, fonte_altura FROM jogadores WHERE jogador_id = 3001").fetchone() == (None, None)
        assert con.execute("PRAGMA foreign_key_check").fetchall() == []
    con.close()


def test_gravar_sqlite_com_erro_mantem_o_arquivo_anterior(tabelas, pa, tmp_path):
    saida = tmp_path / "saida"
    saida.mkdir()
    caminho = saida / "futebol.sqlite"
    pa.gravar_sqlite(tabelas, str(caminho))
    antes = caminho.read_bytes()
    quebradas = dict(tabelas, elencos=tabelas["elencos"] + [(2016, 1, 9999, None, 0, "elenco_brasileirao")])
    with pytest.raises(sqlite3.IntegrityError):
        pa.gravar_sqlite(quebradas, str(caminho))
    assert caminho.read_bytes() == antes
    assert [p.name for p in saida.iterdir()] == ["futebol.sqlite"]  # sem pasta temporária esquecida


def test_gravar_js_traz_json_valido_com_as_tabelas(tabelas, pa, tmp_path):
    caminho = tmp_path / "dados.js"
    pa.gravar_js(tabelas, str(caminho))
    texto = caminho.read_text(encoding="utf-8")
    corpo = texto.split("window.FUTEBOL = ", 1)[1]
    assert corpo.endswith(";\n")
    dados = json.loads(corpo[:-2])["tabelas"]
    assert list(dados) == list(pa.ESQUEMA)
    for nome, info in dados.items():
        assert [c["nome"] for c in info["colunas"]] == [c for c, _, _ in pa.ESQUEMA[nome]["colunas"]]
        assert info["linhas"] == [list(l) for l in tabelas[nome]]


def test_main_grava_csv_sqlite_e_app(base, pa, capsys):
    pasta, _ = base.gravar()
    (base.raiz / "app").mkdir()
    pa.main(str(pasta), str(base.raiz), True)
    saida = base.raiz / "dados" / "versoes" / "v2"
    assert sorted(p.name for p in saida.iterdir()) == [
        "classificacao.csv", "clubes.csv", "elencos.csv", "estados.csv", "futebol.sqlite", "jogadores.csv"]
    assert (base.raiz / "app" / "dados.js").exists()
    impresso = capsys.readouterr().out
    assert "elencos: 200 linhas" in impresso
    assert "alturas por fonte: espn 20" in impresso


def test_linha_de_comando_roda_de_ponta_a_ponta(base):
    pasta, _ = base.gravar()
    r = subprocess.run([sys.executable, str(SCRIPT), str(pasta), "--raiz", str(base.raiz)],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    assert "Tabelas geradas:" in r.stdout
    assert (base.raiz / "dados" / "versoes" / "v2" / "futebol.sqlite").exists()


def test_linha_de_comando_recusa_python_O(base):
    # as conferências são assert, e o -O apaga todas; antes, o script quebrava com KeyError: 1
    pasta, _ = base.gravar()
    r = subprocess.run([sys.executable, "-O", str(SCRIPT), str(pasta), "--raiz", str(base.raiz)],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode != 0
    assert "python -O" in r.stderr and "Traceback" not in r.stderr
    assert not (base.raiz / "dados" / "versoes").exists()


def test_linha_de_comando_sem_a_base_sai_com_mensagem(tmp_path):
    r = subprocess.run([sys.executable, str(SCRIPT), str(tmp_path / "nao-existe"), "--raiz", str(tmp_path)],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 1
    assert "Arquivo ou pasta ausente" in r.stderr and "elencos_serie_a.csv" in r.stderr
    assert "Traceback" not in r.stderr


def test_gitignore_protege_a_base_completa():
    # os termos da ESPN e do Transfermarkt não deixam publicar a base, e o deploy publica app/ inteira
    if shutil.which("git") is None or not (RAIZ / ".git").exists():
        pytest.skip("precisa de um clone git")
    gerados = ["app/dados.js", "dados/complementos/alturas.csv", "dados/versoes/v2/futebol.sqlite",
               "dados/versoes/v2/notas.txt"]
    expostos = [c for c in gerados
                if subprocess.run(["git", "-C", str(RAIZ), "check-ignore", "-q", "--no-index", c]).returncode != 0]
    assert expostos == []

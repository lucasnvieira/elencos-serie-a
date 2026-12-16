"""Base sintética mínima para testar scripts/preparar_app.py sem a base real.

Nenhum dado real entra nos testes: clubes, jogadores e estados são inventados
e cada teste grava os CSVs numa pasta temporária.
"""
import csv
import importlib.util
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
SCRIPT = RAIZ / "scripts" / "preparar_app.py"
ANOS = range(2016, 2026)


def carregar_script():
    spec = importlib.util.spec_from_file_location("preparar_app", SCRIPT)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


@pytest.fixture(scope="session")
def pa():
    return carregar_script()


def _gravar(caminho, colunas, linhas):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with open(caminho, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, colunas)
        w.writeheader()
        w.writerows(linhas)


class BaseSintetica:
    """20 clubes inventados, 10 temporadas e um jogador por clube (IDs 1001 a 1020).

    Os testes mudam as listas abaixo antes de chamar gravar() ou montar().
    """

    COLUNAS_ELENCO = ["temporada", "time_id", "time_nome", "time_slug", "jogador_id", "camisa",
                      "multi_clube_temporada", "fonte_elenco", "posicao", "altura_m", "nacionalidade"]

    def __init__(self, tmp_path, pa):
        self.pa = pa
        self.pasta = tmp_path / "base"
        self.raiz = tmp_path / "raiz"
        self.complementos = self.raiz / "dados" / "complementos"
        campeoes = sorted(set(pa.CAMPEOES.values()))
        slugs = campeoes + [f"clube-{i:02d}" for i in range(len(campeoes) + 1, 21)]
        self.clubes = {i: (f"Clube {i:02d}", slug) for i, slug in enumerate(slugs, start=1)}
        self.jogadores = [self.jogador(1000 + i, f"Jogador {i:02d}") for i in self.clubes]
        self.elencos = [self.elenco(ano, i, 1000 + i, camisa=i) for ano in ANOS for i in self.clubes]
        self.links = []
        for ano in ANOS:
            ordem = sorted(self.clubes, key=lambda i: (self.clubes[i][1] != pa.CAMPEOES[ano], i))
            self.links += [{"temporada": ano, "time_id": i, "time_slug": self.clubes[i][1]} for i in ordem]
        self.estados = [{"uf": f"E{i:02d}", "estado": f"Estado {i:02d}", "regiao": "Sul"} for i in range(1, 28)]
        self.sedes = [{"time_id": i, "time_slug": slug, "cidade": f"Cidade {i:02d}", "uf": "E01"}
                      for i, (_, slug) in self.clubes.items()]
        self.alturas = []
        self.unificados = []

    @staticmethod
    def jogador(jid, nome, posicao="Defensor", altura="1.80", nacionalidade="Brasil"):
        return {"jogador_id": jid, "jogador_nome": nome, "posicao": posicao,
                "altura_m": altura, "nacionalidade": nacionalidade}

    def elenco(self, ano, time_id, jid, camisa="", multi=0, fonte="elenco_brasileirao"):
        """Linha de elenco com o cadastro copiado de jogadores, como faz a consolidação."""
        nome, slug = self.clubes[time_id]
        j = next((j for j in self.jogadores if j["jogador_id"] == jid), self.jogador(jid, ""))
        return {"temporada": ano, "time_id": time_id, "time_nome": nome, "time_slug": slug,
                "jogador_id": jid, "camisa": camisa, "multi_clube_temporada": multi,
                "fonte_elenco": fonte, "posicao": j["posicao"], "altura_m": j["altura_m"],
                "nacionalidade": j["nacionalidade"]}

    def gravar(self):
        _gravar(self.pasta / "elencos_serie_a.csv", self.COLUNAS_ELENCO, self.elencos)
        _gravar(self.pasta / "jogadores.csv", ["jogador_id", "jogador_nome", "posicao", "altura_m", "nacionalidade"],
                self.jogadores)
        _gravar(self.pasta / "links.csv", ["temporada", "time_id", "time_slug"], self.links)
        _gravar(self.complementos / "estados.csv", ["uf", "estado", "regiao"], self.estados)
        _gravar(self.complementos / "clubes_sede.csv", ["time_id", "time_slug", "cidade", "uf"], self.sedes)
        _gravar(self.complementos / "alturas.csv", ["jogador_id", "altura_m", "fonte", "referencia"], self.alturas)
        _gravar(self.complementos / "ids_unificados.csv", ["jogador_id", "jogador_id_fica"], self.unificados)
        return self.pasta, self.complementos

    def montar(self):
        pasta, complementos = self.gravar()
        return self.pa.montar(str(pasta), str(complementos))


@pytest.fixture
def base(tmp_path, pa):
    return BaseSintetica(tmp_path, pa)

# Elencos da Série A

**Veja o projeto:** https://lucasnvieira.github.io/elencos-serie-a/

Relatório de coleta e limpeza de dados: como montei uma base com os elencos do Campeonato Brasileiro Série A de 2016 a 2025, da coleta nas páginas de elenco da ESPN Brasil até a busca, em outras fontes, pelas alturas (o dado que guiou a ideia da análise final) dos jogadores.

## O que o relatório mostra

- **Coleta:** 200 páginas de elenco (20 clubes em 10 temporadas), coletadas com Python (requests e Selenium) depois de um mapeamento simples das requisições do site.
- **Modelagem:** o arquivo único da coleta virou um banco relacional com 5 tabelas ligadas por chaves (diagrama no passo 03).
- **Limpeza e conferências:** vazios viram NULL, textos são aparados, e o script para na primeira conferência que falha (20 clubes por ano, campeão na 1ª posição, chaves únicas e ligadas).
- **Altura em polegadas:** a ESPN guarda a altura em polegadas inteiras, então só existem 19 valores diferentes.
- **Cobertura de altura:** o relatório registra 7.721 de 8.588 linhas de elenco com altura na ESPN (89,9%) e 8.274 após os complementos (96,3%). Cada linha representa um jogador em um clube e uma temporada.
- **O caso Jordan:** dois jogadores com o mesmo nome que a busca automática juntou e a conferência manual separou.

## Estrutura

```
app/index.html            o relatório (HTML, CSS e JavaScript, sem dependências)
scripts/preparar_app.py   o script que monta as tabelas e faz as conferências
```

## Dados e licenças

A base completa **não é publicada** neste repositório. Os elencos e a maior parte das alturas vêm da ESPN, e parte das alturas vem do Transfermarkt, e os termos de uso dos dois não autorizam a redistribuição. O relatório mostra só contagens, médias e poucos exemplos individuais, necessários para explicar o processo. A seção 10 do relatório detalha cada fonte e a sua licença.

| fonte | uso | licença ou termos |
|---|---|---|
| ESPN Brasil | elencos, posições, nacionalidades e 3.049 alturas | não autoriza a redistribuição |
| Transfermarkt | 186 alturas | não autoriza a redistribuição |
| Wikipedia (en e pt) | 189 alturas | CC BY-SA 4.0 |
| Wikidata | 25 alturas | CC0 |

Este é um projeto educacional.

## Abrir o relatório no seu computador

Use Python 3. O relatório inclui os dados agregados dos gráficos e funciona com as fontes do sistema quando as fontes externas estão indisponíveis.

```bash
python -m http.server 8765 --bind 127.0.0.1 --directory app
```

Abra `http://127.0.0.1:8765` no navegador. Se a porta estiver ocupada, troque `8765` no comando e no endereço. Para encerrar o servidor, pressione `Ctrl+C`.

### Gerar as tabelas localmente

O script usa a biblioteca padrão do Python e requer estes arquivos, obtidos e mantidos fora da pasta do relatório:

| caminho | conteúdo e origem |
|---|---|
| `<base>/links.csv` | URLs de elenco da ESPN Brasil, na ordem da classificação final de cada temporada |
| `<base>/elencos_serie_a.csv` e `<base>/jogadores.csv` | páginas de elenco da ESPN Brasil consolidadas por temporada, clube e ID de jogador |
| `<raiz-local>/dados/complementos/estados.csv` e `clubes_sede.csv` | regiões das UFs, conforme o IBGE, e cidades-sede dos clubes |
| `<raiz-local>/dados/complementos/alturas.csv` e `ids_unificados.csv` | alturas confirmadas nas fontes descritas no relatório e mapa dos IDs duplicados revisados |

As páginas de classificação e elenco da ESPN Brasil são as entradas para uma nova coleta. Os CSVs da coleta original e os complementos revisados são arquivos locais. Uma nova coleta pode produzir contagens diferentes.

```bash
python scripts/preparar_app.py "<base>" --raiz "<raiz-local>"
```

O comando grava os CSVs normalizados e `futebol.sqlite` em `<raiz-local>/dados/versoes/v2/`. O relatório continua usando os agregados de `app/index.html`.

## Licença

Código (`app/` e `scripts/`): [MIT](LICENSE). Os números do relatório pertencem às fontes acima e não estão cobertos pela licença MIT.

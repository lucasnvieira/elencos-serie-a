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

## Reproduzir no seu computador

Só é preciso se você quiser ver o relatório sem internet ou mexer nele. Como a base não é publicada, o script de `scripts/` serve como referência do método e não roda sozinho.

```bash
python -m http.server 8765 --directory app
```

Depois, abra http://localhost:8765 no navegador (o endereço aponta para o seu próprio computador).

Os testes usam dados de exemplo, sem a base: `pip install -r requirements-dev.txt`, `python -m pytest -q` e `node --test tests/relatorio.test.mjs`. Eles também rodam no GitHub Actions a cada mudança.

## Licença

Código (`app/` e `scripts/`): [MIT](LICENSE). Os números do relatório pertencem às fontes acima e não estão cobertos pela licença MIT.

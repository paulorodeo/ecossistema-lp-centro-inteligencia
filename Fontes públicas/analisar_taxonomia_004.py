"""Analisa os snapshots do Lote 003 localmente, sem consultar fontes externas."""

from collections import Counter, defaultdict
from itertools import combinations
from math import sqrt
import re

from coletar_lote_002 import write_new
from consolidar_correlacoes import normalized, read


LABELS = ("categories", "assuntos", "tags")
TAXONOMY_TYPES = {"tags":"post_tag","categories":"category","assuntos":"assuntos"}
PROGRAMS = {10: "Café Brasil", 31: "LíderCast", 36: "Cafezinho", 4948: "Café com Leite"}


def main():
    originals = read("WordPress - Categorias e assuntos originais - Lote 003.json")
    originals["tags"] = read("WordPress - Tags originais - Lote 003.json")
    posts = {row["id_original"]: row for batch in (1, 2)
             for row in read(f"WordPress - Lote {batch:03}.json")["itens"]}
    links = read("WordPress - Relações post-taxonomia - Lote 003.json")["posts"]
    post_index = {r["id_original_post"]: r for r in links}
    assert set(post_index) == set(posts)
    pairs = Counter()
    uses = Counter()
    tag_names = {}
    for row in links:
        tags = sorted(set(row["tags"]))
        uses.update(tags)
        pairs.update(combinations(tags, 2))

    mapping = []
    lexical = defaultdict(list)
    for taxonomy in LABELS:
        for term in originals[taxonomy]["termos"]:
            ident = term["id_original"]
            key = normalized(html.unescape(term["nome"]))
            if taxonomy == "tags":
                tag_names[ident] = term["nome"]
            lexical[(taxonomy, key)].append(ident)
            by_category, by_program, by_period = Counter(), Counter(), Counter()
            for post_id in term["ids_originais_posts"]:
                original = posts[post_id]
                year = (original["publicado_em_site"] or "")[:4]
                by_period[year or "desconhecido"] += 1
                cats = post_index[post_id]["categories"]
                by_category.update(cats or ["sem_categoria_publicada"])
                by_program.update([PROGRAMS[c] for c in cats if c in PROGRAMS] or ["sem_programa_identificado_por_categoria"])
            mapping.append({
                "id_original": ident,"taxonomia":TAXONOMY_TYPES[taxonomy],"nome_original":term["nome"],
                "slug_original":term["slug"],"fonte":term["fonte"],"chave_normalizada":key,
                "contagem_api":term["quantidade_informada"],"frequencia_observada":len(term["ids_originais_posts"]),
                "por_categoria_original_id":dict(by_category),"por_programa_indicado_na_categoria":dict(by_program),
                "por_ano_publicado":dict(sorted(by_period.items())),
            })
    tag_keys = {key: ids for (kind, key), ids in lexical.items() if kind == "tags" and key}
    plurals = sorted((key, key[:-1]) for key in tag_keys if len(key)>4 and key.endswith("s") and key[:-1] in tag_keys)
    abbrev = []
    for abbr, full in (("ia","inteligencia artificial"),("mpb","musica popular brasileira"),
                       ("mei","microempreendedor individual"),("ong","organizacao nao governamental"),
                       ("rh","recursos humanos")):
        if abbr in tag_keys and full in tag_keys:
            abbrev.append({"sigla":abbr,"expressao":full,"ids":[tag_keys[abbr],tag_keys[full]],"estado":"candidato"})
    write_new("Mapeamento lexical - Lote 004.json",{
       "recorte_posts":len(posts),"normalizacao":"NFKD, caixa, remoção de diacríticos e tokenização de pontuação e espaços",
       "regra":"Chaves, flexões e siglas constituem pistas para revisão; nunca fundem registros ou polissemia.",
       "registros":mapping,
       "grafias_com_chave_compartilhada":[{"taxonomia":k,"chave":key,"ids":ids} for (k,key),ids in sorted(lexical.items()) if key and len(ids)>1],
       "singular_plural_candidatos":[{"formas":[a,b],"ids":[tag_keys[a],tag_keys[b]]} for a,b in plurals],
       "abreviacoes_candidatas":abbrev,
       "variacoes_ortograficas_fonte":"WordPress - Análise de taxonomias - Lote 003.json",
    })
    edges = [[a,b,n,round(n/sqrt(uses[a]*uses[b]),6)] for (a,b),n in sorted(pairs.items())]
    write_new("Matriz de coocorrência - Lote 004.json",{
        "colunas":["tag_a_id_original","tag_b_id_original","posts_em_comum","similaridade_ochiai"],
        "recorte_posts":len(links),"regra":"Pares de tags distintas no mesmo post, contados uma vez por publicação.",
        "pares":edges,
    })
    top = sorted(edges,key=lambda e:(-e[2],-e[3],e[0],e[1]))[:25]
    print("mapas",len(mapping),"plurais",len(plurals),"abreviações",len(abbrev),"pares",len(edges),flush=True)
    print([(a,tag_names[a],b,tag_names[b],n) for a,b,n,_ in top],flush=True)


if __name__ == "__main__":
    main()

"""Inventaria a taxonomia original e as relações observadas pela REST API."""

from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import html
import itertools
import json
import re
import sqlite3
import unicodedata
from urllib.parse import urlencode
from urllib.request import urlopen

from coletar_lote_002 import ROOT, WP, write_new


DATE = "2026-11-30"
CUTOFF = DATE + "T23:59:59"
TAXONOMIES = ("categories", "assuntos", "tags")


def page(resource, number):
    query = {"per_page": 100, "page": number, "orderby": "id", "order": "asc"}
    if resource == "posts":
        query.update(before=CUTOFF, _fields="id,categories,assuntos,tags")
    else:
        query["_fields"] = "id,name,slug,description,count,link,taxonomy,parent"
    with urlopen(WP + resource + "?" + urlencode(query), timeout=25) as response:
        return int(response.headers["X-WP-Total"]), int(response.headers["X-WP-TotalPages"]), json.load(response)


def normalized(name):
    value = unicodedata.normalize("NFKD", html.unescape(name).casefold())
    value = "".join(c for c in value if not unicodedata.combining(c))
    return " ".join(re.findall(r"\w+", value.replace("_", " ")))


def collect(db, resource, pool):
    total, count, first = page(resource, 1)
    with db:
        db.execute("INSERT OR REPLACE INTO pages VALUES (?, ?, ?, ?, ?)", (resource, CUTOFF, total, 1, json.dumps(first)))
    saved = {p for (p,) in db.execute("SELECT page FROM pages WHERE resource=? AND cutoff=? AND total=?", (resource,CUTOFF,total))}
    futures = {n: pool.submit(page,resource,n) for n in range(1,count+1) if n not in saved}
    errors = {}
    for number, task in futures.items():
        try:
            current_total, current_count, rows = task.result()
            if (current_total,current_count) != (total,count):
                raise ValueError("Cobertura mudou durante a coleta")
            with db:
                db.execute("INSERT OR REPLACE INTO pages VALUES (?, ?, ?, ?, ?)", (resource,CUTOFF,total,number,json.dumps(rows)))
        except (OSError, ValueError, KeyError) as err:
            errors[number] = str(err)
    queried = list(db.execute("SELECT page, payload FROM pages WHERE resource=? AND cutoff=? AND total=? ORDER BY page", (resource,CUTOFF,total)))
    rows = [row for _, batch in queried for row in json.loads(batch)]
    ids = {r["id"] for r in rows}
    coverage = {"total_api":total, "paginas_api":count, "paginas_lidas":[p for p,_ in queried], "ids_unicos":len(ids),
                "erros":errors, "completo":len(queried)==count and len(ids)==len(rows)==total}
    print(resource, {k:v for k,v in coverage.items() if k!="paginas_lidas"}, flush=True)
    return rows, coverage


def similar_tags(terms):
    keys = defaultdict(list)
    for term in terms:
        key = normalized(term["nome"])
        if key:
            keys[key].append(term["id_original"])
    signatures = defaultdict(set)
    for key in keys:
        if len(key) >= 7:
            for signature in {key} | {key[:i]+key[i+1:] for i in range(len(key))}:
                signatures[signature].add(key)
    pairs = set()
    for choices in signatures.values():
        for a,b in itertools.combinations(sorted(choices),2):
            if len(a)==len(b):
                one_edit = sum(x!=y for x,y in zip(a,b)) == 1
            else:
                long, short = (a,b) if len(a)>len(b) else (b,a)
                one_edit = len(long)-len(short)==1 and any(long[:i]+long[i+1:]==short for i in range(len(long)))
            if one_edit:
                pairs.add((a,b))
    return {
        "metodo":"normalização de maiúsculas, diacríticos, pontuação e espaços; distância de uma edição para chaves de pelo menos sete caracteres",
        "equivalencias_graficas_candidatas":[{"chave":k,"ids":ids} for k,ids in sorted(keys.items()) if len(ids)>1],
        "pares_semelhantes":[{"chaves":[a,b],"ids":[keys[a],keys[b]]} for a,b in sorted(pairs)],
        "estado":"somente_revisao",
    }


def main():
    with sqlite3.connect(ROOT / "Checkpoint taxonomias - Lote 003.sqlite") as db, ThreadPoolExecutor(max_workers=4) as pool:
        db.execute("CREATE TABLE IF NOT EXISTS pages (resource TEXT, cutoff TEXT, total INTEGER, page INTEGER, payload TEXT, PRIMARY KEY(resource,cutoff,total,page))")
        payload = {resource: collect(db, resource, pool) for resource in (*TAXONOMIES, "posts")}
    reverse = defaultdict(set)
    relations = []
    for post in payload["posts"][0]:
        item = {"post_id":f"wp-cb-{post['id']}", "id_original_post":post["id"]}
        for kind in TAXONOMIES:
            item[kind] = post.get(kind)
            for term in post.get(kind, []):
                reverse[(kind,term)].add(post["id"])
        relations.append(item)
    vocab = {}
    analysis = {}
    dangling = []
    for kind in TAXONOMIES:
        terms, coverage = payload[kind]
        known = {t["id"] for t in terms}
        dangling.extend({"taxonomia":kind,"id_original":i,"posts":sorted(v)}
                        for (k,i),v in sorted(reverse.items()) if k==kind and i not in known)
        inventory = [{
            "id_original":t["id"],"nome":t["name"],"slug":t["slug"],"descricao":t["description"],
            "tipo_taxonomia":t["taxonomy"],"parent_id_original":t.get("parent"),"quantidade_informada":t["count"],
            "ids_originais_posts":sorted(reverse[(kind,t["id"])]),"url_original":t.get("link"),
            "fonte":WP+kind,"estado_validacao":"observado_na_api",
        } for t in terms]
        vocab[kind] = {"cobertura":coverage,"termos":inventory}
        frequencies = Counter(len(t["ids_originais_posts"]) for t in inventory)
        analysis[kind] = {
            "frequencia_observada_distribuicao":dict(sorted(frequencies.items())),
            "sem_uso_informado":[t["id_original"] for t in inventory if not t["quantidade_informada"]],
            "sem_uso_observado":[t["id_original"] for t in inventory if not t["ids_originais_posts"]],
            "divergencias_contagem":[{"id":t["id_original"],"api":t["quantidade_informada"],"observado":len(t["ids_originais_posts"])}
                                    for t in inventory if t["quantidade_informada"]!=len(t["ids_originais_posts"])],
        }
    analysis["grafias"] = similar_tags(vocab["tags"]["termos"])
    write_new("WordPress - Tags originais - Lote 003.json", {"coleta":DATE,**vocab["tags"]})
    write_new("WordPress - Categorias e assuntos originais - Lote 003.json", {"coleta":DATE,**{k:vocab[k] for k in ("categories","assuntos")}})
    write_new("WordPress - Relações post-taxonomia - Lote 003.json", {
        "coleta":DATE,"fonte":WP+"posts","corte":CUTOFF,"cobertura":payload["posts"][1],"posts":relations,"termos_sem_ficha":dangling})
    write_new("WordPress - Análise de taxonomias - Lote 003.json", {"coleta":DATE,**analysis})


if __name__ == "__main__":
    main()

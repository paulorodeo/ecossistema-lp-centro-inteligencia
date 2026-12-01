"""Registra equivalências exatas de episódios entre Portal e RSS."""

from collections import defaultdict
import json
import re
import unicodedata

from coletar_lote_002 import ROOT, write_new


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def normalized(title):
    text = unicodedata.normalize("NFKD", title or "")
    text = "".join(char for char in text if not unicodedata.combining(char))
    return " ".join(re.findall(r"\w+", text.casefold()))


def main():
    rss = read("RSS programas - Lote 002.json")
    old_feed = read("RSS LíderCast - Lote 001.json")
    old_relations = read("Correspondências confirmadas.json")
    reviewed = read("Correspondências candidatas.json")
    existing = {(r["origem_id"], r["destino_id"]) for r in old_relations + reviewed}
    feeds_by_category = {31: "lc", 36: "cz", 10: "cb", 4948: "cl"}
    prefixes = {"lc": "lidercast", "cz": "cafezinho", "cb": "cafe brasil"}
    by_program_title = defaultdict(list)
    for feed in rss["feeds"]:
        code = feed["programa_id"]
        entries = list(feed["itens"]) + (old_feed["itens"] if code == "lc" else [])
        for entry in entries:
            by_program_title[(code, normalized(entry["titulo_original"]))].append((entry, feed["fonte"]))

    wp = read("WordPress - Lote 001.json")["itens"] + read("WordPress - Lote 002.json")["itens"]
    provisional = defaultdict(list)
    by_feed_id = defaultdict(list)
    for post in wp:
        title = normalized(post["titulo_original"])
        codes = {feeds_by_category[c] for c in post["categorias_originais_ids"] if c in feeds_by_category}
        # Exige programa e número no título de ambas as fontes.
        choices = [code for code in codes
                   if code in prefixes and re.match(r"^"+prefixes[code]+r"(?: expresso)? \d+\b", title)]
        if len(choices) != 1:
            continue
        matches = by_program_title.get((choices[0], title), [])
        if len(matches) == 1:
            item, feed_url = matches[0]
            provisional[post["id"]].append((post, item, feed_url))
            by_feed_id[item["id"]].append(post["id"])
    confirmed = []
    for origin, triples in provisional.items():
        post, episode, feed_url = triples[0]
        if len(by_feed_id[episode["id"]]) != 1 or (origin, episode["id"]) in existing:
            continue
        confirmed.append({"origem_id": origin, "destino_id": episode["id"], "tipo": "mesma_obra",
                          "natureza": "inferida", "status": "verificado", "confianca": "alta",
                          "metodo": "Mesmo programa, número e título normalizado, com correspondência única nas duas fontes",
                          "evidencias": [post["url"], feed_url], "guid_rss": episode["guid"],
                          "observacao": "Identidade editorial no nível do episódio. As manifestações mantêm os IDs de origem."})
    write_new("Correspondências confirmadas - Lote 002.json", confirmed)
    print(len(confirmed), flush=True)


if __name__ == "__main__":
    main()

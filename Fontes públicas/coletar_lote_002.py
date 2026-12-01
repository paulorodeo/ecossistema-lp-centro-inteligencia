"""Coleta metadados públicos, sem textos integrais, áudios ou credenciais."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import html
import json
from pathlib import Path
import xml.etree.ElementTree as ET
from urllib.parse import urlencode
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parent
WP = "https://portal.lucianopires.com.br/wp-json/wp/v2/"
OMNY = "https://www.omnycontent.com/d/playlist/4dc4c11a-5a07-47d5-a5d5-b3b50010fd77"
FEEDS = {
    "lc": "96b1993c-7047-47e4-a6db-b40101365c75/e1cf8bf6-ae5b-4ccc-9499-b40101365c7e",
    "cb": "d4cef5c8-cee0-4ac8-a2e5-b4010135e689/676eef67-39ad-4721-a8d2-b4010135e69d",
    "cz": "65fc11a8-fe14-41ff-95da-b401013597b8/1d2138df-440b-4846-b037-b401013597c3",
    "cl": "4bb8524e-9d5a-4c66-98a9-b4010134d6c9/7cd088e0-d2c7-483e-a1b5-b4010134d6d5",
    "cm": "d4cef5c8-cee0-4ac8-a2e5-b4010135e689/51cae7d3-fa3c-4192-ba93-b405015927be",
}
FEED_DISCOVERY = {
    "lc": "https://itunes.apple.com/lookup?id=1007913628&country=br",
    "cb": "https://itunes.apple.com/lookup?id=191182582&country=br",
    "cz": "https://itunes.apple.com/lookup?id=1281343582&country=br",
    "cl": "https://itunes.apple.com/search?term=cafe%20com%20leite%20luciano%20pires&entity=podcast&country=br&limit=8",
    "cm": "https://itunes.apple.com/search?term=cafe%20com%20leite%20luciano%20pires&entity=podcast&country=br&limit=8",
}


def write_new(name, data):
    with (ROOT / name).open("x", encoding="utf-8") as output:
        json.dump(data, output, ensure_ascii=False, indent=2)
        output.write("\n")


def wp_page(kind, page, cutoff):
    params = {"per_page": 100, "page": page, "orderby": "id", "order": "asc"}
    if kind == "posts":
        params.update(before=cutoff, _fields="id,link,title,date,date_gmt,modified,categories,type")
    else:
        params.update(_fields="id,name,slug,parent,count,link")
    url = WP + kind + "?" + urlencode(params)
    with urlopen(url, timeout=18) as response:
        return json.load(response), int(response.headers["X-WP-TotalPages"]), int(response.headers["X-WP-Total"])


def collect_wordpress(date, last_page):
    previous = json.loads((ROOT / "WordPress - Lote 001.json").read_text(encoding="utf-8"))
    existing = {item["id"] for item in previous["itens"]}
    cutoff = date + "T23:59:59"
    first, available, source_total = wp_page("posts", 1, cutoff)
    end = min(last_page, available)
    pages = {1: first}
    failures = {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {n: pool.submit(wp_page, "posts", n, cutoff) for n in range(2, end + 1)}
        for number, future in futures.items():
            try:
                rows, total_pages, total = future.result()
                if (total_pages, total) != (available, source_total):
                    raise ValueError("A contagem da fonte mudou durante a coleta")
                pages[number] = rows
            except (OSError, ValueError, KeyError) as error:
                failures[number] = type(error).__name__
    records = {}
    for page, rows in sorted(pages.items()):
        for row in rows:
            key = f"wp-cb-{row['id']}"
            records[key] = {
                "id": key, "id_original": row["id"], "titulo_original": html.unescape(row["title"]["rendered"]),
                "url": row["link"], "publicado_em_site": row.get("date"), "publicado_em_utc": row.get("date_gmt"),
                "atualizado_em_site": row.get("modified"), "categorias_originais_ids": row["categories"],
                "tipo_original": row["type"], "pagina_observada": page,
            }
    categories, category_pages, category_total = wp_page("categories", 1, cutoff)
    for n in range(2, category_pages + 1):
        rows, _, _ = wp_page("categories", n, cutoff)
        categories.extend(rows)
    new = [r for k, r in records.items() if k not in existing]
    missing = sorted(set(range(1, available + 1)) - pages.keys())
    coverage = {
        "total_informado_api": source_total, "total_paginas_api": available, "paginas_coletadas": sorted(pages),
        "paginas_pendentes": missing, "falhas": failures,
        "id_unicos_das_paginas": len(records), "completo_no_recorte": not missing and len(records) == source_total,
        "novos": len(new), "comparados_com_lote_001": len(existing & records.keys()), "categorias_informadas_api": category_total,
    }
    write_new("WordPress - Lote 002.json", {
        "fonte": WP + "posts", "coletado_em": date, "corte_data_local_do_portal": cutoff,
        "ordenacao": "id ascendente", "por_pagina": 100, "cobertura": coverage,
        "categorias": categories, "itens": new,
    })
    print("WordPress", json.dumps(coverage, ensure_ascii=False), flush=True)


def collect_feed(program, slug):
    url = f"{OMNY}/{slug}/podcast.rss"
    with urlopen(url, timeout=24) as response:
        channel = ET.parse(response).getroot().find("channel")
    records = {}
    def value(element, field):
        return element.findtext(field)
    entries = channel.findall("item")
    for item in entries:
        guid = value(item, "guid")
        if not guid:
            continue
        key = f"rss-{program}-{guid}"
        records[key] = {
            "id": key, "guid": guid, "titulo_original": value(item, "title"),
            "url": value(item, "link"), "publicado_em_rss": value(item, "pubDate"),
        }
    return {
        "programa_id": program, "programa": value(channel, "title"), "fonte": url,
        "descoberta": FEED_DISCOVERY[program], "total_observado": len(entries),
        "guid_unicos": len(records), "sem_guid": sum(not value(item, "guid") for item in entries),
        "itens": list(records.values()),
    }


def collect_rss(date):
    before = json.loads((ROOT / "RSS LíderCast - Lote 001.json").read_text(encoding="utf-8"))
    existing = {item["id"] for item in before["itens"]}
    feeds = []
    failures = {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {key: pool.submit(collect_feed, key, slug) for key, slug in FEEDS.items()}
        for key, future in futures.items():
            try:
                feed = future.result()
            except (OSError, ET.ParseError, AttributeError) as error:
                failures[key] = type(error).__name__
                continue
            feed["itens"] = [item for item in feed["itens"] if item["id"] not in existing]
            feeds.append(feed)
    write_new("RSS programas - Lote 002.json", {"coletado_em": date, "falhas": failures, "feeds": feeds})
    print("RSS", [(f["programa"], f["total_observado"], f["guid_unicos"], len(f["itens"])) for f in feeds],
          "falhas", failures, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fonte", choices=["wordpress", "rss"])
    parser.add_argument("--data", required=True)
    parser.add_argument("--ultima-pagina", type=int, default=10)
    args = parser.parse_args()
    if args.fonte == "wordpress":
        collect_wordpress(args.data, args.ultima_pagina)
    else:
        collect_rss(args.data)


if __name__ == "__main__":
    main()

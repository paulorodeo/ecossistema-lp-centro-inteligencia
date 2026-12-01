"""Extrai links de descrições públicas do RSS e preserva divergências por GUID."""

from concurrent.futures import ThreadPoolExecutor
import html
import xml.etree.ElementTree as ET
from urllib.request import urlopen

from coletar_lote_002 import FEEDS, OMNY, write_new
from coletar_referencias import URL, identify


def collect(code, slug):
    source = f"{OMNY}/{slug}/podcast.rss"
    with urlopen(source, timeout=25) as response:
        channel = ET.parse(response).getroot().find("channel")
    entries = channel.findall("item")
    references = {}
    first = {}
    duplicates = []
    for item in entries:
        guid = item.findtext("guid")
        if not guid:
            continue
        fields = {key: item.findtext(key) for key in ("guid", "title", "link", "pubDate")}
        if guid in first:
            duplicates.append({"guid": guid, "primeira_ocorrencia": first[guid], "outra_ocorrencia": fields})
        else:
            first[guid] = fields
        description = item.findtext("description") or ""
        for raw in URL.findall(html.unescape(description)):
            ref = identify(raw)
            if ref is None:
                continue
            origin = f"rss-{code}-{guid}"
            ref.update(origem_id=origin, url_fonte=fields["link"], tipo="referencia", natureza="explicita",
                       status="verificado", metodo="URL na descrição pública do RSS", confianca="alta",
                       evidencias=[source, fields["link"]] if fields["link"] else [source])
            references[(origin, ref["destino_id"])] = ref
    return {"feed_id": code, "fonte": source, "total_observado": len(entries), "guid_unicos": len(first),
            "referencias": list(references.values()), "duplicatas_no_feed": duplicates}


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {code: pool.submit(collect, code, slug) for code, slug in FEEDS.items()}
        results = []
        failures = {}
        for code, task in futures.items():
            try:
                results.append(task.result())
            except (OSError, ET.ParseError, AttributeError) as error:
                failures[code] = type(error).__name__
    write_new("Referências YouTube em RSS - Lote 002.json", {"feeds": results, "falhas": failures})
    print([(f["feed_id"], len(f["referencias"]), len(f["duplicatas_no_feed"])) for f in results], failures)

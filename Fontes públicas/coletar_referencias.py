"""Extrai referências públicas ao YouTube, com retomada por página."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import html
import json
import re
import sqlite3
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import urlopen

from coletar_lote_002 import ROOT, WP, write_new


AUTHOR_WP = "https://lucianopires.com.br/wp-json/wp/v2/"
YT_DOMAINS = {"youtube.com", "www.youtube.com", "m.youtube.com", "www.youtube-nocookie.com", "youtube-nocookie.com", "youtu.be"}
ID = re.compile(r"[A-Za-z0-9_-]{11}$")
URL = re.compile(r"(?:https?:)?//(?:www\.|m\.)?(?:youtube\.com|youtube-nocookie\.com|youtu\.be)/[^\s<>\"']+", re.I)


def identify(raw):
    url = raw.rstrip(".,;:!)\u00a0")
    parsed = urlsplit("https:" + url if url.startswith("//") else url)
    if parsed.hostname not in YT_DOMAINS:
        return None
    segments = parsed.path.strip("/").split("/")
    query = parse_qs(parsed.query)
    surface = segments[0]
    if parsed.hostname == "youtu.be":
        video = surface
    elif surface in {"embed", "shorts", "live", "v"} and len(segments) > 1:
        video = segments[1]
    elif surface == "watch":
        video = query.get("v", [""])[0]
    else:
        video = ""
    if ID.fullmatch(video):
        return {"destino_id": f"yt-{video}", "youtube_video_id": video,
                "url_destino": f"https://www.youtube.com/watch?v={video}", "superficie": surface}
    playlist = query.get("list", [""])[0]
    if re.fullmatch(r"[A-Za-z0-9_-]{10,}", playlist):
        return {"destino_id": f"yt-playlist-{playlist}", "youtube_playlist_id": playlist,
                "url_destino": f"https://www.youtube.com/playlist?list={playlist}", "superficie": surface}
    if surface == "channel" or surface.startswith("@") or surface in {"c", "user"}:
        path = "/" + "/".join(segments[:2] if surface in {"channel", "c", "user"} else segments[:1])
        return {"destino_id": f"yt-canal:{path}", "url_destino": "https://www.youtube.com" + path, "superficie": surface}
    return None


def extract_reference_page(base, kind, prefix, cutoff, page):
    params = {"per_page": 100, "page": page, "orderby": "id", "order": "asc",
              "_fields": "id,link,title,date,content"}
    if kind == "posts":
        params["before"] = cutoff
    url = base + kind + "?" + urlencode(params)
    with urlopen(url, timeout=25) as response:
        rows = json.load(response)
        total = int(response.headers["X-WP-Total"])
        pages = int(response.headers["X-WP-TotalPages"])
    references = {}
    for row in rows:
        for raw in URL.findall(html.unescape(row["content"]["rendered"])):
            ref = identify(raw)
            if ref is None:
                continue
            origin = f"{prefix}-{row['id']}"
            ref.update(origem_id=origin, url_fonte=row["link"], tipo="referencia", natureza="explicita",
                       status="verificado", metodo="URL no corpo publicado", confianca="alta",
                       evidencias=[row["link"]])
            references[(origin, ref["destino_id"])] = ref
    return total, pages, [row["id"] for row in rows], list(references.values())


def collect(checkpoint, base, kind, prefix, cutoff):
    seed = extract_reference_page(base, kind, prefix, cutoff, 1)
    total, pages = seed[:2]
    with checkpoint:
        checkpoint.execute("CREATE TABLE IF NOT EXISTS pages (prefix TEXT, cutoff TEXT, page INTEGER, total INTEGER, payload TEXT, PRIMARY KEY (prefix, cutoff, page))")
        checkpoint.execute("INSERT OR REPLACE INTO pages VALUES (?, ?, ?, ?, ?)", (prefix, cutoff, 1, total, json.dumps(seed)))
    saved = {i for (i,) in checkpoint.execute("SELECT page FROM pages WHERE prefix=? AND cutoff=? AND total=?",
              (prefix, cutoff, total))}
    failures = {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {n: pool.submit(extract_reference_page, base, kind, prefix, cutoff, n)
                   for n in range(1, pages + 1) if n not in saved}
        for page, future in futures.items():
            try:
                result = future.result()
                if result[:2] != seed[:2]:
                    raise ValueError("Total mudou durante a paginação")
                with checkpoint:
                    checkpoint.execute("INSERT OR REPLACE INTO pages VALUES (?, ?, ?, ?, ?)",
                                       (prefix, cutoff, page, total, json.dumps(result)))
            except (OSError, ValueError, KeyError) as error:
                failures[page] = type(error).__name__
    batches = list(checkpoint.execute("SELECT page, payload FROM pages WHERE prefix=? AND cutoff=? AND total=? ORDER BY page",
                                      (prefix, cutoff, total)))
    unique_origins = set()
    edges = {}
    for page, payload in batches:
        _, _, origins, refs = json.loads(payload)
        unique_origins.update(origins)
        for ref in refs:
            edges[(ref["origem_id"], ref["destino_id"])] = ref
    return {
        "fonte": base + kind, "total_fonte": total, "publicacoes_lidas": len(unique_origins),
        "paginas_lidas": [n for n, _ in batches], "paginas_faltantes": sorted(set(range(1, pages + 1)) - {n for n, _ in batches}),
        "falhas": failures, "referencias": list(edges.values()),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", required=True)
    date = parser.parse_args().data
    cutoff = date + "T23:59:59"
    with sqlite3.connect(ROOT / "Checkpoint referências YouTube.sqlite") as checkpoint:
        sources = [collect(checkpoint, WP, "posts", "wp-cb", cutoff),
                   collect(checkpoint, AUTHOR_WP, "pages", "wp-lp-pagina", cutoff)]
    output_name = "Referências YouTube - Lote 002.json"
    if (ROOT / output_name).exists():
        output_name = f"Referências YouTube - Lote 002 retomada {date}.json"
    write_new(output_name, {"coletado_em": date, "fontes": sources})
    print([(f["publicacoes_lidas"], f["total_fonte"], len(f["referencias"]), f["paginas_faltantes"]) for f in sources], flush=True)


if __name__ == "__main__":
    main()

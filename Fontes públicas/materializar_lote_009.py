"""Materializa o cofre V2, localmente, a partir dos inventários preservados."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from datetime import date
from email.utils import parsedate_to_datetime
from hashlib import sha256
from pathlib import Path
import html
import json
import os
import re
import unicodedata

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "Fontes públicas"
VAULT = "Luciano Pires — Knowledge Vault"
START = "<!-- LOTE 009: inicio gerado -->"
END = "<!-- LOTE 009: fim gerado -->"
PROGRAMS = dict(cb="Canal Café Brasil", lc="LíderCast", cz="Cafezinho", cl="Café com Leite", cm="Café Brasil Musical")
GROUPS = {"publicacao_wordpress": "05 - Artigos e Reflexões", "episodio_podcast": "03 - Episódios",
          "obra_bibliografica": "04 - Livros e Obras", "palestra": "06 - Palestras",
          "ficha_premium": "07 - Cursos e Coleções", "formulacao_intelectual": "08 - Conceitos Autorais",
          "entidade": "10 - Pessoas"}
WP1, WP2 = "WordPress - Lote 001.json", "WordPress - Lote 002.json"
WP_PAGES = "WordPress - Tipos e páginas.json"
WP_TAGS = "WordPress - Tags originais - Lote 003.json"
WP_TAX = "WordPress - Categorias e assuntos originais - Lote 003.json"
WP_MAP = "WordPress - Relações post-taxonomia - Lote 003.json"
BIB = "Inventário bibliográfico - Lote 003.json"
TALKS = "Livros e Palestras - Lote 002.json"
POD = "RSS programas - Lote 002.json"
POD1 = "RSS LíderCast - Lote 001.json"
PEOPLE = "Diretório LíderCast revisado - Lote 006.json"
ENT = "Registro inicial de entidades - Lote 003.json"
CONCEPTS = "Registro de conceitos e formulações - Lote 006.json"
TAX = "Taxonomia Semântica V1.1 - Lote 005.json"
VOC = "Vocabulário operacional - Lote 006.json"
AUDIO = "Inventário audiovisual consolidado - Lote 003.json"
YT = "YouTube - Lote 001.json"
PREMIUM = "../Lote 001 - Café Brasil Premium.json"
MATRIX = "Matriz semântica em escala - Lote 007.jsonl"
APPLICATIONS = "Matriz necessidade-conteúdo - Lote 008.jsonl"
NEEDS = "Catálogo de necessidades humanas - Lote 008.json"
GRAPH = "Knowledge Graph lógico - Lote 008.json"
UNKNOWN = "Não informado no inventário"
LIMIT = 75


def read(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def jsonl(name):
    with (DATA / name).open(encoding="utf-8") as stream:
        return list(map(json.loads, stream))


def data_path(name):
    return (DATA / name).resolve().relative_to(ROOT).as_posix()


def fold(text):
    return "".join(c for c in unicodedata.normalize("NFKD", str(text).casefold()) if not unicodedata.combining(c))


def text(value):
    result = html.unescape(str(value or ""))
    result = re.sub(r"[\x80-\x9f]", lambda m: m[0].encode("latin-1").decode("cp1252", errors="replace"), result)
    result = re.sub(r"\s+", " ", result).strip()
    return result.replace("[", "［").replace("]", "］").replace("|", "¦").replace("<", "‹").replace(">", "›")


def fname(key):
    if len(key) <= 52 and re.fullmatch(r"[a-z0-9-]+", key):
        return key
    return re.sub(r"[^a-z0-9-]", "-", key.lower())[:25].rstrip("-") + "-" + sha256(key.encode()).hexdigest()[:16]


def iso(raw):
    if not raw:
        return None
    try:
        return date.fromisoformat(raw[:10]).isoformat()
    except ValueError:
        try:
            return parsedate_to_datetime(raw).date().isoformat()
        except (TypeError, ValueError, OverflowError):
            return None


def url_label(url, label="Abrir fonte original"):
    return f"[{text(label)}](<{url}>)" if url and url.startswith(("http://", "https://")) else UNKNOWN


def write(path, content):
    if path.exists() and path.read_text(encoding="utf-8") == content:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(content, encoding="utf-8", newline="\n")
    os.replace(temp, path)


def yaml_lines(props):
    def literal(value):
        data = json.dumps(value, ensure_ascii=False)
        return re.sub(r"[\x7f-\x9f\u2028\u2029]", lambda m: f"\\u{ord(m[0]):04x}", data)
    return "\n".join(f"{key}: {literal(value)}" for key, value in props.items())


class Vault:
    def __init__(self, root):
        self.root = root
        self.notes = {}
        self.records = {}
        self.locations = {}
        for note in sorted(root.rglob("*.md")):
            sample = note.read_text(encoding="utf-8")
            if sample.startswith("---\n") and START not in sample.split("---\n", 2)[1]:
                match = re.search(r"^id: [\"']?([a-zA-Z0-9_:-]+)", sample.split("---\n", 2)[1], re.M)
                if match and "<!-- LOTE 009: ficha -->" not in sample:
                    self.notes.setdefault(match[1], note.relative_to(root).with_suffix("").as_posix())

    def generate(self, path, title, body, props=None, first=False):
        file = self.root / (path + ".md")
        prior = file.read_text(encoding="utf-8") if file.exists() else ""
        block = START + "\n" + body.strip() + "\n" + END
        if START in prior:
            before, rest = prior.split(START, 1)
            _, after = rest.split(END, 1)
            if props and "<!-- LOTE 009: ficha -->" in before:
                regular = re.compile(r"(?ms)^# LOTE 009: inicio propriedades\n.*?^# LOTE 009: fim propriedades$")
                before, count = regular.subn(lambda _: "# LOTE 009: inicio propriedades\n" + yaml_lines(props)
                                              + "\n# LOTE 009: fim propriedades", before)
                assert count == 1, path
            result = before + block + after
        elif prior and first:
            heading, _, former_body = prior.partition("\n")
            result = heading + "\n\n" + block + "\n\n## Índice das 18 áreas\n\n" + former_body.lstrip("\n")
        elif prior:
            result = prior + ("" if prior.endswith("\n\n") else "\n" if prior.endswith("\n") else "\n\n") + block + "\n"
        else:
            front = f"---\n# LOTE 009: inicio propriedades\n{yaml_lines(props)}\n# LOTE 009: fim propriedades\n---\n<!-- LOTE 009: ficha -->\n\n" if props else ""
            result = front + f"# {text(title)}\n\n" + block + "\n\n## Anotações pessoais\n"
        if path == "00 - Meu Acervo" and first:
            original = "\n\n## Índice das 18 áreas\n\nCofre piloto com seis registros editoriais e 18 áreas de navegação.\n"
            updated = "\n\n## Índice das 18 áreas\n\nO acervo de Luciano Pires está organizado em 18 áreas para explorar obras, episódios, pessoas, temas e necessidades.\n"
            result = result.replace(original, updated, 1)
        write(file, result)

    def add(self, key, title, folder, source, **fields):
        assert key not in self.records, key
        title = title or "Registro " + key
        path = self.notes.get(key) or f"{folder}/{fname(key)}"
        self.records[key] = dict(id=key, titulo=title, path=path, fonte=data_path(source), **fields)
        self.locations[key] = (path, None, title)

    def alias(self, key, canonical, source=None):
        self.locations[key] = self.locations[canonical]
        if source:
            self.records[canonical].setdefault("origens", {})[key] = data_path(source)

    def link(self, key, title=None):
        if key not in self.locations:
            return "`" + key + "`"
        path, heading, default = self.locations[key]
        label = text(title or default).replace("#", "＃").replace("^", "＾")
        return "[[" + path + ("#" + heading if heading else "") + "|" + label + "]]"

    def nav(self, path, title):
        return "[[" + path + "|" + text(title) + "]]"

    def index(self, path, title, keys, intro="", parent=None, descriptions=None):
        head = [intro, f"[[{parent}|Voltar ao índice]]" if parent else "[[00 - Meu Acervo]]"]
        names = [self.link(key) + ((" · " + descriptions[key]) if descriptions and key in descriptions else "") for key in keys]
        if len(names) <= LIMIT:
            body = head + [""] + ["- " + entry for entry in names]
        else:
            body = head + [""]
            for idx, start in enumerate(range(0, len(names), LIMIT), 1):
                page = path + f" - {idx:02}"
                label = f"{start + 1} a {min(start + LIMIT, len(names))}"
                body.append("- " + self.nav(page, label))
                self.generate(page, title + " · " + label, f"[[{path}|Voltar ao índice]]\n\n" +
                              "\n".join("- " + entry for entry in names[start:start + LIMIT]))
        self.generate(path, title, "\n".join(body))

    def segments(self, path, title, items, intro=""):
        pages = [intro, "[[00 - Meu Acervo]]", ""]
        for idx, start in enumerate(range(0, len(items), LIMIT), 1):
            segment = path + f" - {idx:03}"
            label = f"{start + 1} a {min(start + LIMIT, len(items))}"
            pages.append("- " + self.nav(segment, label))
            sections = [f"[[{path}|Voltar ao índice]]"]
            for key, heading, label, body in items[start:start + LIMIT]:
                assert key not in self.locations, key
                self.locations[key] = (segment, heading, label)
                sections.append(f"## {heading}\n\n**{text(label)}**\n\n{body}")
            self.generate(segment, title + " · " + label, "\n\n".join(sections))
        self.generate(path, title, "\n".join(pages))

    def render(self, rec):
        key = rec["id"]
        title = rec["titulo"]
        props = {"id": key, "titulo_original": rec.get("titulo_original", title), "titulo_exibicao": text(title), "aliases": [text(title)],
                 "natureza_editorial": rec["natureza"], "programas_ids": rec.get("programas", []),
                 "serie_ou_colecao": rec.get("serie"), "publicado_em": rec.get("data"), "autor": rec.get("autor"),
                 "url_original": rec.get("url"), "manifestacoes_ids": [m["id"] for m in rec.get("manifestacoes", [])],
                 "areas_candidatas_ids": rec.get("areas", []), "macrocategorias_candidatas_ids": rec.get("macros", []),
                 "tema_principal_candidato_id": rec.get("principal"), "temas_secundarios_candidatos_ids": rec.get("secundarios", []),
                 "evidencia_niveis": rec.get("niveis", []), "estado_classificacao": rec.get("estado", "inventariado"),
                 "curadoria": rec.get("curadoria", "pendente"), "acesso": rec.get("acesso", "fonte_no_recorte"),
                 "reutilizacao": rec.get("direitos", "nao_confirmada"), "proveniencia": rec["fonte"],
                 "data_coleta": rec.get("coleta"), "versao_ficha": "V2-L009"}
        paragraphs = ["## Ficha do inventário", "", f"`{key}` · {text(rec['natureza'].replace('_', ' '))} · {url_label(rec.get('url'))}",
                      "", f"- **Publicação:** {props['publicado_em'] or UNKNOWN}",
                      f"- **Autor documentado:** {text(props['autor']) if props['autor'] else UNKNOWN}",
                      f"- **Classificação:** {text(props['estado_classificacao'])} · curadoria {text(props['curadoria'])}",
                      f"- **Evidência:** {', '.join(props['evidencia_niveis']) or UNKNOWN}",
                      f"- **Acesso:** {text(props['acesso'].replace('_', ' '))} · reutilização {text(props['reutilizacao'].replace('_', ' '))}",
                      f"- **Proveniência:** `{rec['fonte']}` · coleta {props['data_coleta'] or UNKNOWN}"]
        if rec.get("descricao"):
            paragraphs += ["", "### Descrição editorial registrada", "", text(rec["descricao"])]
        if rec.get("resumo"):
            paragraphs += ["", "### Nota de evidência anterior", "", text(rec["resumo"])]
        labels = (("Programas", "programas"), ("Áreas candidatas", "areas"), ("Macrocategorias candidatas", "macros"),
                  ("Temas e termos candidatos", "termos"), ("Conceitos candidatos", "conceitos"), ("Metodologias candidatas", "metodos"),
                  ("Obras referenciadas", "obras"), ("Pessoas, participações e entidades", "pessoas"),
                  ("Necessidades com vínculo candidato", "necessidades"), ("Referências audiovisuais", "videos"),
                  ("Relações documentadas ou candidatas", "relacionados"))
        for label, field in labels:
            if rec.get(field):
                paragraphs += [f"- **{label}:** " + ", ".join(self.link(k) for k in rec[field])]
        if rec.get("principal"):
            paragraphs += ["- **Tema principal candidato:** " + self.link(rec["principal"])]
        if rec.get("pendencias"):
            paragraphs += ["- **Pendências:** " + ", ".join(text(x.replace("_", " ")) for x in rec["pendencias"])]
        if rec.get("arestas"):
            paragraphs += ["", "### Relações registradas no grafo", ""]
            for edge in rec["arestas"]:
                paragraphs.append(f"- {self.link(edge['alvo'])} · {text(edge['tipo'])} · {text(edge['estado'])} · `{edge['id']}`.")
        if rec.get("body"):
            paragraphs += ["", rec["body"]]
        manifestations = rec.get("manifestacoes", [])
        if manifestations:
            paragraphs += ["", "### Manifestações de origem", ""]
            for m in manifestations:
                paragraphs += [f"- {url_label(m.get('url'), m.get('titulo_original') or m['id'])} · `{m['id']}`" +
                               (f" · GUID `{m['guid']}`" if m.get("guid") else "") +
                               (f" · {text(m['data_original'])}" if m.get("data_original") else "")]
                original = m.get("taxonomia_original", {})
                for field, label in (("categories", "Categorias"), ("assuntos", "Assuntos"), ("tags", "Tags"),
                                     ("categorias_da_ficha", "Categorias da ficha"), ("categoria_vitrine", "Categoria da vitrine")):
                    if original.get(field):
                        values = original[field]
                        values = values if isinstance(values, list) else [values]
                        rendered = ", ".join(self.link(field + ":" + str(x)) if field + ":" + str(x) in self.locations else text(x) for x in values) if field != "tags" else ", ".join(self.locations.get("tags:" + str(x), (None, None, str(x)))[2] + f" (`{x}`)" for x in values)
                        paragraphs.append(f"  - {label}: {rendered}")
        self.generate(rec["path"], title, "\n".join(paragraphs), props)


def title_of(row):
    return row.get("titulo_original") or row.get("titulo") or row.get("rotulo")


def seed_aux(v):
    original_wp = {}
    for name in (WP1, WP2):
        for row in read(name)["itens"]:
            original_wp[row["id"]] = (name, row, "2026-11-30" if name == WP2 else None)
    feed_list = read(POD)["feeds"]
    for feed in feed_list:
        code = feed["programa_id"]
        for row in feed["itens"]:
            original_wp[row["id"]] = (POD, row, "2026-11-30")
    for row in read(POD1)["itens"]:
        original_wp[row["id"]] = (POD1, row, None)
    for name, key in ((BIB, "obras"), (TALKS, "palestras"), (PREMIUM, "itens"), (CONCEPTS, "registros")):
        raw = read(name)
        for row in raw[key]:
            original_wp[row["id"]] = (name, row, raw.get("coleta") or raw.get("data_coleta"))
    entity_data = read(ENT)
    for row in entity_data["confirmadas"] + entity_data["candidatas"]:
        original_wp.setdefault(row["id"], (ENT, row, "2026-11-30"))
    for row in read("../Amostra.json")["unidades"]:
        if row["id"].startswith("cbp-"):
            original_wp.setdefault(row["id"], ("../Amostra.json", row, None))
    for code, title in PROGRAMS.items():
        feed = next(row for row in feed_list if row["programa_id"] == code)
        v.add("programa-rss-" + code, title, "02 - Programas/Fichas", POD, natureza="programa", url=feed["fonte"],
              coleta="2026-11-30", estado="feed_observado", body=f"**Ocorrências no feed:** {feed['total_observado']}")
    return original_wp, feed_list


def seed_units(v, originals, units):
    periods, podcast, written, premium, by_type = (defaultdict(list) for _ in range(5))
    pilot = {r["id"]: r for r in read("Matriz de classificação final - Lote 006.json")["itens"]}
    for row in units:
        kind = row["natureza_editorial"]
        if kind == "referencia_audiovisual":
            continue
        key = row["id"]
        if key in v.records:
            rec = v.records[key]
            rec["manifestacoes"] = row["manifestacoes"]
            rec["origens"] = {m["id"]: rec["fonte"] for m in row["manifestacoes"]}
            for m in row["manifestacoes"]:
                v.alias(m["id"], key)
            kinds_for_key = by_type[kind]
            kinds_for_key.append(key)
            continue
        source, raw, collected = originals.get(key, (ENT, {}, None))
        direct = next(m for m in row["manifestacoes"] if m["id"] == key)
        published = iso(direct.get("data_original"))
        programs = row["programas_observados"]
        title = row["titulo_original"]
        period = published[:4] if published else "Sem data"
        category = direct["taxonomia_original"].get("categoria_vitrine") or "Cursos - captura do menu"
        target = GROUPS[kind]
        main_feed = direct["feed"]
        if kind == "episodio_podcast":
            main_feed = main_feed or "cb"
            prefix = fold(title or "")
            for prefix_name, code in (("lidercast", "lc"), ("cafezinho", "cz"), ("cafe com leite", "cl"), ("cafe brasil musical", "cm")):
                if prefix.startswith(prefix_name):
                    main_feed = code
                    break
            target += f"/{PROGRAMS[main_feed]}/{period}"
            podcast[main_feed, period].append(key)
        elif kind == "publicacao_wordpress":
            target += "/" + period
            written[period].append(key)
        elif kind == "ficha_premium":
            target += "/Fichas Premium"
            premium[category].append(key)
        elif kind == "entidade" and ("organiz" in str(row.get("tipo_catalogado")) or key.startswith("org-")):
            target = "11 - Organizações/Fichas"
        elif kind == "entidade":
            target += "/Entidades"
        else:
            target += "/Fichas"
        if kind in {"episodio_podcast", "publicacao_wordpress", "obra_bibliografica", "palestra", "ficha_premium"}:
            periods[period].append(key)
        by_type[kind].append(key)
        evid = row["proveniencia_documental"]
        body = ""
        if kind == "formulacao_intelectual":
            body = "### Atribuição intelectual\n\n" + text(raw.get("origem_intelectual") or row.get("informacao_de_atribuicao"))
            if raw.get("definicao_operacional"):
                body += "\n\n**Definição operacional do projeto:** " + text(raw["definicao_operacional"])
            if raw.get("definicao_autoral_documentada"):
                item = raw["definicao_autoral_documentada"]
                body += "\n\n**Paráfrase documentada:** " + text(item["parafrase"]) + " · " + url_label(item["fonte"])
        if kind == "entidade":
            body = "**Estado de identificação:** " + text(raw.get("estado") or row.get("informacao_de_atribuicao"))
            for item in raw.get("ocorrencias", []):
                body += "\n\n- " + text(item["metodo"]) + " · " + (url_label(item["fonte"]) if item["fonte"].startswith(("https://", "http://")) else text(item["fonte"]))
        for e in evid:
            if e.get("url") and e.get("localizador"):
                body += "\n\n- " + url_label(e["url"], e["localizador"])
        manifestations = []
        for m in row["manifestacoes"]:
            msource, mraw, mdate = originals.get(m["id"], (source, {}, None))
            manifestations.append({**m, "guid": mraw.get("guid"), "fonte": data_path(msource), "coleta": mdate})
        v.add(key, title, target, source, natureza=kind, titulo_original=title, url=direct["url"],
              programas=programs, serie=category if kind == "ficha_premium" else None, data=published, coleta=collected,
              estado=row["estado"], curadoria=row["curadoria_semantica"], niveis=row["niveis_evidencia"],
              acesso="acesso_integral_" + str(raw.get("acesso_integral") or "nao_verificado") if kind == "ficha_premium" else "fonte_no_recorte",
              pendencias=row["ambiguidades"], areas=row["areas_candidatas"], macros=row["macrocategorias_candidatas"],
              principal=row["tema_principal_candidato"], secundarios=row["temas_secundarios_candidatos"],
              termos=[t["termo_id"] for t in row["termos_candidatos"]], conceitos=row["conceitos_candidatos"], metodos=row["metodologias_candidatas"],
              pessoas=list(dict.fromkeys(e["id"] for e in row["entidades_e_relacoes_preservadas"])),
              obras=row["obras_referenciadas_ids"], manifestacoes=manifestations, body=body,
              resumo=next((pilot[m["id"]]["evidencia"].get("nota") for m in manifestations if m["id"] in pilot and pilot[m["id"]]["evidencia"].get("nota")), None),
              descricao=raw.get("descricao_original") or raw.get("descricao"),
              autor=raw.get("autoria") or None, origens={m["id"]: m["fonte"] for m in manifestations})
        for m in manifestations:
            v.alias(m["id"], key)
    return periods, podcast, written, premium, by_type


def add_public_pages(v):
    dates = read(WP_PAGES)
    ids = []
    for section in ("portal", "site_autor"):
        for r in dates[section]["paginas"]:
            key = r["id"]
            ids.append(key)
            v.add(key, title_of(r), "05 - Artigos e Reflexões/Páginas públicas", WP_PAGES,
                  natureza="pagina_wordpress", url=r["url"], data=iso(r.get("publicado_em_site")),
                  coleta=dates["data_coleta"], niveis=["E0", "E1", "E2"])
    return ids


def add_bibliography(v):
    bib = read(BIB)
    grouped = defaultdict(list)
    all_ids = []
    for kind, suffix, records in (("edicao", "Edições", bib["edicoes_por_isbn"]), ("oferta", "Ofertas", bib["ofertas"])):
        for r in records:
            key = r["id"]
            title = ((r.get("titulo_referenciado") or r.get("titulo") or "Edição") + " · " + r["isbn13"]) if kind == "edicao" else title_of(r)
            work = r.get("obra_id") or r.get("obra_referenciada_id")
            grouped[work].append(key)
            all_ids.append(key)
            notes = ["**Estado bibliográfico:** " + text(r.get("estado") or r.get("classe_normalizada"))]
            if kind == "edicao":
                notes += [f"**ISBN-13:** `{r['isbn13']}` · ano informado {r.get('ano_informado') or UNKNOWN}"]
                if r.get("nota"):
                    notes.append(text(r["nota"]))
            elif r.get("edicao_isbn_id_confirmada"):
                notes += [f"Edição confirmada no registro: `{r['edicao_isbn_id_confirmada']}`"]
            v.add(key, title, "04 - Livros e Obras/" + suffix, BIB, natureza=kind,
                  url=r.get("url") or r.get("fonte"), coleta=bib["coleta"], obras=[work] if work else [], body="\n\n".join(notes))
    for key, related in grouped.items():
        if key in v.records:
            v.records[key]["relacionados"] = related
    return all_ids


def add_taxonomy(v):
    tax = read(TAX)
    vocab = read(VOC)["termos"]
    terms = {row["id"]: row for row in tax["areas"] + tax["macrocategorias"] + vocab}
    for key, row in terms.items():
        heading = row.get("nome") or row["preferencial"]
        kind = "area" if key.startswith("area-") else "macrocategoria" if key.startswith("macro-") else row["tipo"]
        if key in v.records:
            continue
        source = TAX if kind in {"area", "macrocategoria"} else VOC
        v.add(key, heading, "09 - Temas e Subtemas/Vocabulário", source, natureza=kind,
              estado=row.get("estado_validacao") or tax["estado"], url=next(iter(row.get("fontes", [])), None))
    return tax, terms


def add_historical_taxonomy(v):
    old = read(WP_TAX)
    rows = []
    for kind, data in old.items():
        if kind not in {"categories", "assuntos"}:
            continue
        for r in data["termos"]:
            key = kind + ":" + str(r["id_original"])
            rows.append((key, fname(key), r["nome"], f"- ID original `{r['id_original']}` · {kind} · " +
                         f"{r['quantidade_informada']} publicações informadas na API.\n- {url_label(r.get('url_original'))}"))
    v.segments("09 - Temas e Subtemas/Categorias e assuntos originais", "Categorias e assuntos originais", rows)
    tags = read(WP_TAGS)["termos"]
    rows = []
    for r in sorted(tags, key=lambda t: (fold(t["nome"]), t["id_original"])):
        key = "tags:" + str(r["id_original"])
        rows.append((key, "tag-" + str(r["id_original"]), r["nome"],
                     f"- ID original `{r['id_original']}` · {r['quantidade_informada']} informadas na API · "
                     f"{len(r['ids_originais_posts'])} vínculos observados no recorte.\n- {url_label(r['url_original'])}"))
    v.segments("09 - Temas e Subtemas/Tags/Tags originais", "Tags históricas do WordPress", rows,
               "Rótulos da taxonomia editorial original. As fichas de publicação mostram as tags observadas em cada post.")
    return old, tags


def add_audiovisual(v, units):
    av = read(AUDIO)
    channel = read(YT)
    prior = {r["id"]: r for r in channel["itens"]}
    av_by_id = {r["id"]: r for r in av["videos"]}
    refs = defaultdict(list)
    for r in av["referencias"]:
        refs[r["origem_id"]].append(r)
    known = [r for r in units if r["natureza_editorial"] == "referencia_audiovisual"]
    for r in known:
        key = r["id"]
        if r["titulo_original"]:
            info = prior.get(key, {})
            url = r["manifestacoes"][0]["url"]
            v.add(key, r["titulo_original"], "15 - Mapas de Conhecimento/Audiovisual/Fichas", YT,
                  natureza="video_identificado_no_indice", url=url, coleta=channel["coletado_em"],
                  acesso="disponibilidade_pendente", estado="afiliacao_pendente", niveis=r["niveis_evidencia"],
                  descricao=info.get("descricao_original"), pendencias=["afiliação e disponibilidade ainda não verificadas"])
    segments = []
    for key, r in sorted(av_by_id.items(), key=lambda kv: kv[1]["youtube_video_id"].casefold()):
        if key in v.locations:
            continue
        label = r["titulo_original"] or "Vídeo " + r["youtube_video_id"]
        views = r["estado_afiliacao"], r["estado_disponibilidade"]
        segments.append((key, fname(key), label, f"- {url_label(r['url_original'], 'Abrir vídeo no YouTube')} · {len(r['referencias_ids'])} referências. "
                         f"Afiliação {views[0]} · disponibilidade {views[1]}."))
    base = "15 - Mapas de Conhecimento/Audiovisual"
    v.segments(base + "/Vídeos citados", "Vídeos citados pelo acervo", segments,
               "IDs de vídeo referenciados pelo acervo. O título aparece quando consta no inventário.")
    legacy = []
    for key, r in sorted(prior.items()):
        if key not in v.locations:
            legacy.append((key, fname(key), r["titulo_original"] or "Vídeo " + r["youtube_video_id"],
                           f"- {url_label(r['url_original'], 'Abrir vídeo no YouTube')} · afiliação a verificar."))
    v.segments(base + "/IDs candidatos históricos", "IDs candidatos do levantamento inicial", legacy,
               "Itens do levantamento inicial ainda sem ficha ou seção no recorte de vídeos citados.")
    v.index(base + "/Levantamento inicial", "Levantamento inicial do canal", sorted(prior),
            intro="A filiação dos 54 IDs observados no levantamento inicial segue a verificar. Três títulos foram identificados no índice público.")
    for note in [r for r in v.records.values() if r["natureza"] == "video_identificado_no_indice"]:
        note["body"] = "### Estado de identificação\n\nTítulo observado no índice público do YouTube. Afiliação e disponibilidade seguem pendentes."
    ref_items = []
    for r in av["referencias"]:
        source = v.link(r["origem_id"]) if r["origem_id"] in v.locations else url_label(r.get("url_fonte"), "Fonte de origem")
        target = v.link(r["destino_id"]) if r["destino_id"] in v.locations else url_label(r["url_destino"], r["superficie"])
        ref_items.append((r["id"], r["id"], "Referência · " + r["superficie"], f"- Origem {source} · destino {target}.\n- Registro: {text(r['metodo'])}."))
    v.segments(base + "/Ocorrências de referência", "Ocorrências de referência", ref_items,
               "Links observados em publicações e feeds, incluindo destinos de vídeo, canal e playlist.")
    for key, found in refs.items():
        if key not in v.locations:
            continue
        unit_path = v.locations[key][0]
        for target in units_by_paths(v, unit_path):
            target.setdefault("videos", []).extend(dict.fromkeys(r["destino_id"] if r["destino_id"] in v.locations else r["id"] for r in found))
    return av, channel


def units_by_paths(v, path):
    """Recupera a ficha canônica, inclusive quando a origem é uma manifestação."""
    key = v.by_path.get(path)
    return (v.records[key],) if key else ()


def add_people(v, graph):
    directory = read(PEOPLE)
    editions = []
    participants = defaultdict(list)
    episodes = []
    for ep in directory["episodios"]:
        episode_id = ep["episodio_id"]
        episodes.append(episode_id)
        for person in ep["participacoes"]:
            key, name = person["id"], person["nome_no_titulo"]
            participants[episode_id].append(key)
            pages = [f"**Papel registrado:** {text(person['papel'])} · {text(person['estado'])}.",
                     "**Episódio:** " + v.link(episode_id)]
            if person.get("entidade_id_confirmada"):
                pages.append("**Identidade documentada:** " + v.link(person["entidade_id_confirmada"]))
            for evidence in person["evidencia"]:
                pages.append(f"- {evidence['nivel']} · " + url_label(evidence["url"], evidence["localizador"]))
            if str(ep["numero"]) == "433":
                pages.append("**LíderCast 433:** há versões conflitantes para o crédito. " + v.nav("17 - Pendências/Revisão e conflitos", "Ver pendências"))
            v.add(key, name, "10 - Pessoas/Ocorrências/" + (fold(name)[:1].upper() if re.match(r"[a-z]", fold(name)) else "Outros"), PEOPLE,
                  natureza="ocorrencia_de_participacao", url=ep["fonte"], pessoas=[person["entidade_id_confirmada"]] if person.get("entidade_id_confirmada") else [],
                  relacionados=[episode_id], estado=person["estado"], niveis=sorted({e["nivel"] for e in person["evidencia"]}), body="\n\n".join(pages))
            editions.append(key)
    for episode_id, keys in participants.items():
        for rec in units_by_paths(v, v.locations[episode_id][0]):
            rec["pessoas"] = list(dict.fromkeys(rec.get("pessoas", []) + keys))
    extra_entities = []
    extras = {"pessoa", "pessoa_creditada_no_registro", "participante_documentado_por_registro", "organizacao", "programa",
              "candidato_convidado", "candidato_evento", "evento_ou_processo"}
    for node in graph["nos"]:
        key, kind = node["id"], node["tipo"]
        if key in v.locations or kind not in extras:
            continue
        folder = ("11 - Organizações/Fichas" if kind == "organizacao" else "02 - Programas/Fichas" if kind == "programa" else
                  "12 - Eventos/Fichas" if "evento" in kind else "10 - Pessoas/Entidades")
        v.add(key, node["rotulo"], folder, GRAPH, natureza=kind, url=node.get("fonte"), estado="conforme_grafo_logico")
        extra_entities.append(key)
    return directory, editions, episodes, extra_entities


def add_needs(v):
    people = read(NEEDS)["necessidades"]
    applications = jsonl(APPLICATIONS)
    folders = {"problema": "Problemas", "objetivo": "Objetivos", "competencia": "Competências", "contexto": "Contextos"}
    files = ("Registro de objetivos e problemas - Lote 008.json", "Registro de competências e contextos - Lote 008.json")
    for source in files:
        for group in read(source).values():
            for row in group:
                key, kind = row["id"], row["tipo"]
                v.add(key, row["rotulo"], f"13 - Necessidades e Objetivos/{folders[kind]}", source,
                      natureza=kind, estado=row["estado"], necessidades=[row["necessidade_id"]], body="Faceta editorial do projeto.")
    for r in people:
        v.add(r["id"], r["formulacao_natural"], "13 - Necessidades e Objetivos/Fichas", NEEDS,
              natureza=r["tipo_intencao"], estado=r["estado_validacao"], termos=r["termos_relacionados_ids"],
              estado_original=r["estado_original"], conceitos=[], relacionados=list(r["facetas_ids"].values()))
    for r in people:
        links = [a for a in applications if a["necessidade_id"] == r["id"]]
        body = [f"**Objetivo editorial:** {text(r['descricao_operacional'])}",
                f"**Formulações alternativas:** {', '.join(map(text, r['aliases']))}",
                f"**Estado anterior:** {text(r['estado_original']) if r['estado_original'] else 'Proposta do Lote 008'}",
                "### Conteúdos com aplicação candidata", "A validação humana e os direitos de reutilização seguem pendentes."]
        for a in links:
            body.append(f"- {v.link(a['conteudo_id'])} · {v.link(a['termo_mediador_id'])} · {a['nivel_evidencia']}. "
                        f"{text(a['justificativa'])} {url_label(a['fonte'], 'Fonte da evidência')}")
            v.records[a["conteudo_id"]].setdefault("necessidades", []).append(r["id"])
        v.records[r["id"]]["body"] = "\n\n".join(body)
    return people, applications


def ordered(v, keys):
    return sorted(dict.fromkeys(keys), key=lambda k: (fold(v.locations[k][2]), k))


def taxonomy_navigation(v, tax, terms, units, applications):
    index = defaultdict(list)
    for row in units:
        if row["id"] not in v.records:
            continue
        for key in [t["termo_id"] for t in row["termos_candidatos"]] + row["areas_candidatas"] + row["macrocategorias_candidatas"]:
            index[key].append(row["id"])
    assoc = defaultdict(list)
    for r in tax["associacoes"]:
        for a, b in ((r["origem"], r["destino"]), (r["destino"], r["origem"])):
            assoc[a].append(v.link(b) + " · " + text(r["estado"]))
    for key, r in terms.items():
        record = v.records[key]
        old = record.get("body", "")
        bits = []
        if r.get("definicao_candidata") or r.get("definicao_operacional"):
            bits.append("**Definição do vocabulário:** " + text(r.get("definicao_operacional") or r["definicao_candidata"]))
        if r.get("aliases"):
            bits.append("**Aliases:** " + ", ".join(map(text, r["aliases"])))
        tags = [v.link("tags:" + str(x)) for x in r.get("ids_tags_originais", [])]
        if tags:
            bits.append("**Tags históricas correspondentes:** " + ", ".join(tags))
        for field, label in (("superiores", "Hierarquia superior"), ("subordinados", "Hierarquia subordinada"),
                             ("associados", "Termos associados")):
            if r.get(field):
                bits.append(f"**{label}:** " + ", ".join(v.link(x) for x in r[field]))
        if assoc[key]:
            bits.append("**Relações associativas da V1.1:** " + ", ".join(assoc[key]))
        if r.get("estado_validacao"):
            bits.append("**Estado do vocabulário:** " + text(r["estado_validacao"]))
        if index[key]:
            path = "09 - Temas e Subtemas/Conteúdos por termo/" + fname(key)
            v.index(path, "Conteúdos candidatos · " + record["titulo"], ordered(v, index[key]),
                    intro="Classificações temáticas candidatas com curadoria pendente.", parent=record["path"])
            bits.append(v.nav(path, f"Consultar {len(set(index[key]))} conteúdos candidatos de {record['titulo']}"))
        related_needs = [a["necessidade_id"] for a in applications if a["termo_mediador_id"] == key or key in a["conceitos_documentais_ids"]]
        if related_needs:
            bits.append("**Intenções com vínculo candidato:** " + ", ".join(v.link(n) for n in dict.fromkeys(related_needs)))
        record["body"] = "\n\n".join([old, *bits]).strip()
    v.index("09 - Temas e Subtemas/Áreas e macrocategorias", "Áreas e macrocategorias",
            list(r["id"] for r in tax["areas"] + tax["macrocategorias"]), intro="Hierarquia da Taxonomia Semântica V1.1.")
    v.index("09 - Temas e Subtemas/Termos controlados", "Termos controlados", ordered(v, terms.keys() - {r["id"] for r in tax["areas"] + tax["macrocategorias"]}),
            intro="Vocabulário de 131 termos. Definições, estados, aliases e ligações estão nas fichas.")


def grouped_index(v, parent, title, groups, intro):
    children = []
    for label, keys in groups:
        path = parent + " - " + label
        children.append(f"- {v.nav(path, label)} · {len(set(keys))} fichas")
        v.index(path, title + " · " + label, ordered(v, keys), parent=parent)
    v.generate(parent, title, intro + "\n\n[[00 - Meu Acervo]]\n\n" + "\n".join(children))


def map_note(v, path, title, introduction, entries):
    v.generate(path, title, introduction + "\n\n[[00 - Meu Acervo]]\n\n" + "\n".join("- " + v.nav(key, label) for key, label in entries))


def build_navigation(v, periods, podcast, written, premium, kinds, pages, bib, directory, participation, episodes, people, needs, applications):
    entries = []
    programs_path = "03 - Episódios/Explorar podcasts"
    for code, name in PROGRAMS.items():
        path = f"03 - Episódios/{name}/Índice por ano"
        keys = [(year, values) for (feed, year), values in sorted(podcast.items(), reverse=True) if feed == code]
        grouped_index(v, path, name, keys, "Episódios organizados pelo programa exibido. A ficha guarda os feeds e as manifestações de origem.")
        entries.append((path, name))
        program = v.records["programa-rss-" + code]
        program["body"] += "\n\n" + v.nav(path, "Navegar pelos episódios do programa")
        feed_ids = [key for key in v.locations if key.startswith("rss-" + code + "-")]
        by_feed = f"02 - Programas/Manifestacoes/Feed - {name}"
        existing_owners = {v.by_path[v.locations[key][0]] for key in feed_ids}
        v.index(by_feed, f"Manifestações do feed · {name}", ordered(v, existing_owners),
                intro=f"{len(feed_ids)} ocorrências de origem. Fichas compartilhadas podem reunir várias ocorrências.")
        program["body"] += "\n\n" + v.nav(by_feed, "Consultar as fichas das manifestações do feed")
    map_note(v, programs_path, "Explorar podcasts", "Episódios com data conhecida são agrupados por ano de publicação.", entries)
    grouped_index(v, "05 - Artigos e Reflexões/Publicações por ano", "Artigos e reflexões", sorted(written.items(), reverse=True),
                  "Publicações do Portal organizadas por ano. As equivalências documentadas Portal–RSS aparecem nas fichas de episódios.")
    v.index("05 - Artigos e Reflexões/Páginas públicas inventariadas", "Páginas públicas inventariadas", ordered(v, pages))
    grouped_index(v, "15 - Mapas de Conhecimento/Períodos/Explorar por ano", "Períodos de publicação", sorted(periods.items(), reverse=True),
                  "Mistura de formatos com data editorial observada. A seção Sem data reúne fichas sem data confirmada.")
    v.index("04 - Livros e Obras/Bibliografia", "Obras e bibliografia", ordered(v, kinds["obra_bibliografica"]),
            intro="Cada obra liga às edições e ofertas documentadas. Um ISBN observado não confirma automaticamente a edição de uma oferta.")
    v.index("04 - Livros e Obras/Índice de edições e ofertas", "Edições e ofertas", ordered(v, bib))
    v.index("06 - Palestras/Índice de palestras", "Palestras", ordered(v, kinds["palestra"]))
    grouped_index(v, "07 - Cursos e Coleções/Café Brasil Premium", "Café Brasil Premium",
                  sorted(premium.items()), "Índice dos cartões observados na vitrine e duas referências do menu de Cursos. O acesso integral e as permissões seguem pendentes.")
    v.index("08 - Conceitos Autorais/Conceitos e formulações", "Conceitos e formulações", ordered(v, kinds["formulacao_intelectual"]),
            intro="As fichas distinguem formulações, metodologias, referências a terceiros e atribuições em revisão.")
    grouped = defaultdict(list)
    for key in participation:
        label = fold(v.locations[key][2])[:1].upper()
        grouped[label if re.match(r"[A-Z]", label) else "Outros"].append(key)
    group_path = "10 - Pessoas/Convidados/Por nome"
    grouped_index(v, group_path, "Ocorrências de convidados por nome", sorted(grouped.items()),
                  "443 ocorrências no diretório LíderCast. Rótulos recorrentes podem corresponder a pessoas diferentes.")
    v.index("10 - Pessoas/Convidados/Episódios do LíderCast", "Episódios do diretório LíderCast", ordered(v, episodes))
    repeats = ["Repetição de rótulo no diretório. Cada participação mantém seu identificador e sua evidência.", ""]
    for entry in directory["nomes_recorrentes"]:
        first = entry["ocorrencias"][0]["rotulo_original"]
        repeats.append(f"- **{text(first)}** · " + ", ".join(v.link(r["participacao_id"], v.locations[r["episodio_id"]][2]) for r in entry["ocorrencias"]))
    v.generate("10 - Pessoas/Convidados/Nomes recorrentes", "Nomes recorrentes no LíderCast", "\n".join(repeats))
    entities = ordered(v, kinds["entidade"] + people)
    v.index("10 - Pessoas/Índice de entidades", "Entidades registradas", entities,
            intro="Pessoas, organizações e outras entidades com estados de identificação documentados na base.")
    v.index("11 - Organizações/Índice de organizações", "Organizações documentadas e candidatas",
            [key for key in entities if v.records[key]["path"].startswith("11 - Organizações/")])
    v.index("12 - Eventos/Índice de eventos", "Eventos e contextos",
            [key for key in entities if v.records[key]["path"].startswith("12 - Eventos/")])
    map_note(v, "10 - Pessoas/Pessoas e convidados", "Pessoas e convidados",
             "As fichas individualizam ocorrências e pessoas identificadas. Abra um episódio para ver temas e fontes disponíveis.", [
                 (group_path, "Convidados do LíderCast por nome"), ("10 - Pessoas/Convidados/Episódios do LíderCast", "Episódios do diretório"),
                 ("10 - Pessoas/Convidados/Nomes recorrentes", "Participações recorrentes por rótulo"),
                 ("10 - Pessoas/Índice de entidades", "Entidades e estado de identificação"),
                 ("11 - Organizações/Índice de organizações", "Organizações documentadas e candidatas")])
    v.index("13 - Necessidades e Objetivos/Explorar necessidades", "Necessidades e objetivos", ordered(v, [r["id"] for r in needs]),
            intro="17 intenções. Cada ficha liga problema, objetivo, competência, contexto, tema e conteúdos candidatos.")
    application_sources = {a["conteudo_id"] for a in applications}
    v.index("13 - Necessidades e Objetivos/Conteúdos por aplicação", "Conteúdos com aplicação candidata", ordered(v, application_sources),
            intro="31 vínculos do Lote 008 com validação humana pendente. As fichas ligam às respectivas necessidades.")
    for folder, label in (("Problemas", "problema"), ("Objetivos", "objetivo"), ("Competências", "competencia"), ("Contextos", "contexto")):
        v.index(f"13 - Necessidades e Objetivos/Índice de {folder.lower()}", folder,
                ordered(v, (r["id"] for r in v.records.values() if r["natureza"] == label and ("-008-" in r["id"]))))

    panel = [
        (programs_path, "Podcasts e episódios"), ("02 - Programas/02 - Programas", "Programas e feeds"),
        ("05 - Artigos e Reflexões/Publicações por ano", "Artigos e reflexões"), ("04 - Livros e Obras/Bibliografia", "Livros e obras"),
        ("06 - Palestras/Índice de palestras", "Palestras"), ("07 - Cursos e Coleções/Café Brasil Premium", "Café Brasil Premium, cursos e coleções"),
        ("10 - Pessoas/Pessoas e convidados", "Pessoas e convidados"), ("08 - Conceitos Autorais/Conceitos e formulações", "Conceitos e metodologias"),
        ("09 - Temas e Subtemas/Áreas e macrocategorias", "Áreas do conhecimento"), ("09 - Temas e Subtemas/Termos controlados", "Temas e subtemas"),
        ("13 - Necessidades e Objetivos/Explorar necessidades", "Necessidades humanas"), ("15 - Mapas de Conhecimento/Períodos/Explorar por ano", "Períodos"),
        ("15 - Mapas de Conhecimento/Recursos audiovisuais", "Referências audiovisuais"), ("15 - Mapas de Conhecimento/Ecossistema Café Brasil", "Mapas de conhecimento"),
        ("00 - Governança/Fontes do acervo", "Fontes"), ("17 - Pendências/Revisão e conflitos", "Pendências e curadoria")]
    entry = v.nav("00 - Governança/Guia para Luciano", "Comece pelo guia do cofre")
    v.generate("00 - Meu Acervo", "Meu Acervo",
               "## Explore o patrimônio intelectual\n\n" + entry + "\n\n" + "\n".join("- " + v.nav(key, label) for key, label in panel), first=True)
    map_note(v, "15 - Mapas de Conhecimento/Ecossistema Café Brasil", "Ecossistema Café Brasil",
             "Mapas do patrimônio, das aplicações e das relações entre as fontes.", panel[:13] + [panel[14], panel[15], (
                 "15 - Mapas de Conhecimento/Matriz de correlação multiplataforma", "Correlações multiplataforma"), (
                 "15 - Mapas de Conhecimento/Mapa de aplicações do conhecimento — Lote 008", "Aplicações do conhecimento"), (
                 "09 - Temas e Subtemas/Tags/Tags originais", "Taxonomia histórica"), (
                 "09 - Temas e Subtemas/Categorias e assuntos originais", "Categorias e assuntos históricos"), (
                 "13 - Necessidades e Objetivos/Conteúdos por aplicação", "Conteúdos por aplicação")])
    map_note(v, "15 - Mapas de Conhecimento/Recursos audiovisuais", "Referências audiovisuais",
              "A origem da referência está documentada. Afiliação e disponibilidade dos vídeos permanecem em verificação. "
              "O recorte do canal ainda tem zero vídeos, playlists, Shorts e lives confirmados por ID.", [
                  ("15 - Mapas de Conhecimento/Audiovisual/Vídeos citados", "Vídeos citados pelo acervo"),
                  ("15 - Mapas de Conhecimento/Audiovisual/Ocorrências de referência", "Ocorrências de referência"),
                  ("15 - Mapas de Conhecimento/Audiovisual/Levantamento inicial", "IDs candidatos do levantamento inicial"),
                  ("15 - Mapas de Conhecimento/Playlists e séries do YouTube", "Playlists e seções observadas"),
                  ("15 - Mapas de Conhecimento/Inventário de Shorts e lives", "Shorts e transmissões"),
                  ("17 - Pendências/Backlog da V3", "Verificação na V3")])
    for folder, path, label in [("02 - Programas", programs_path, "Explorar os podcasts"),
                                ("03 - Episódios", programs_path, "Explorar episódios por programa e ano"),
                                ("04 - Livros e Obras", "04 - Livros e Obras/Bibliografia", "Navegar pela bibliografia"),
                                ("05 - Artigos e Reflexões", "05 - Artigos e Reflexões/Publicações por ano", "Navegar pelas publicações"),
                                ("06 - Palestras", "06 - Palestras/Índice de palestras", "Navegar pelas palestras"),
                                ("07 - Cursos e Coleções", "07 - Cursos e Coleções/Café Brasil Premium", "Navegar pela vitrine Premium"),
                                ("08 - Conceitos Autorais", "08 - Conceitos Autorais/Conceitos e formulações", "Navegar pelos conceitos"),
                                ("09 - Temas e Subtemas", "09 - Temas e Subtemas/Termos controlados", "Navegar pelo vocabulário"),
                                ("10 - Pessoas", "10 - Pessoas/Pessoas e convidados", "Localizar pessoas e convidados"),
                                ("13 - Necessidades e Objetivos", "13 - Necessidades e Objetivos/Explorar necessidades", "Explorar as 17 intenções"),
                                ("15 - Mapas de Conhecimento", "15 - Mapas de Conhecimento/Ecossistema Café Brasil", "Explorar mapas consolidados"),
                                ("17 - Pendências", "17 - Pendências/Revisão e conflitos", "Pendências e conflitos da V2")]:
        v.generate(folder + "/" + folder, folder, "## Navegação do acervo\n\n" + v.nav(path, label))


def reconciliation(units, originals, feeds, tags, historical_tax, bibli, av, directory, needs, applications, graph, terms):
    tag_links = read(WP_MAP)["posts"]
    taxonomy_rel = Counter({field: sum(len(row[field]) for row in tag_links) for field in ("categories", "assuntos", "tags")})
    manifestations = [m for row in units for m in row["manifestacoes"]]
    states = Counter(row["estado"] for row in units)
    programs = Counter(m["feed"] for m in manifestations if m["feed"])
    stats = {
        "manifestacoes": len(manifestations), "unidades": len(units), "wordpress_posts": sum(m["natureza_editorial"] == "publicacao_wordpress" for m in manifestations),
        "wordpress_paginas": sum(len(read(WP_PAGES)[site]["paginas"]) for site in ("portal", "site_autor")),
        "feeds": len(feeds), "rss_ocorrencias": programs.total(), "rss_guid_distintos": len({raw.get("guid") for _, raw, _ in originals.values() if raw.get("guid")}),
        "lidercast_episodios": len(directory["episodios"]), "participacoes": sum(len(e["participacoes"]) for e in directory["episodios"]),
        "portal_rss_equivalencias": read("Processamento e equivalências - Lote 007.json")["processamento"]["unioes_por_metodo"]["equivalencia_editorial_verificada"],
        "youtube_ids_referenciados": len(av["videos"]), "youtube_referencias": len(av["referencias"]),
        "tags": len(tags), "categorias": len(historical_tax["categories"]["termos"]), "assuntos": len(historical_tax["assuntos"]["termos"]),
        "post_taxonomia": taxonomy_rel.total(), "obras": len(bibli["obras"]), "isbns": len(bibli["edicoes_por_isbn"]), "ofertas": len(bibli["ofertas"]),
        "palestras": len(read(TALKS)["palestras"]), "premium_vitrine": len(read(PREMIUM)["itens"]),
        "premium_total": sum(m["natureza_editorial"] == "ficha_premium" for m in manifestations),
        "termos": len(read(VOC)["termos"]), "areas": len(read(TAX)["areas"]), "macrocategorias": len(read(TAX)["macrocategorias"]),
        "conceitos": len(read(CONCEPTS)["registros"]), "candidatos": states["candidata"], "principal_candidato": sum(bool(row["tema_principal_candidato"]) for row in units),
        "evidencia_insuficiente": states["sem_evidencia_suficiente"], "catalogados_natureza": states["catalogado_em_sua_natureza"],
        "necessidades": len(needs), "facetas": sum(len(r["facetas_ids"]) for r in needs), "necessidade_tema": len(jsonl("Matriz necessidade-tema - Lote 008.jsonl")),
        "aplicacoes_candidatas": len(applications), "aplicacoes_pendentes": len(read("Conflitos e pendências - Lote 008.json")["pares"]),
        "grafo_nos": len(graph["nos"]), "grafo_relacoes": len(graph["relacoes"])}
    targets = dict(zip(stats, [14731,11192,6430,34,5,3885,2440,465,443,2094,4255,5406,6476,15,8,23594,10,8,27,18,32,34,131,5,10,12,2792,320,8303,97,17,68,28,31,55,8114,10336]))
    diffs = {key: {"esperado": targets[key], "recontado": value} for key, value in stats.items() if targets[key] != value}
    return {"contagens": stats, "diferencas": diffs, "dimensoes": [
        "6.430 posts e 34 páginas WordPress são conjuntos editoriais distintos.",
        "3.885 ocorrências de feed têm 2.440 GUIDs distintos. O Lote 007 também consolida equivalências Portal–RSS e concordâncias de manifestação.",
        "4.255 IDs referenciados e 5.406 ocorrências contam destinos e ligações, respectivamente. Há 542 ocorrências para outras superfícies.",
        "O recorte do Lote 007 contém 4.257 unidades audiovisuais: 4.255 IDs referenciados mais dois títulos observados no índice histórico fora do recorte.",
        "Premium: 32 cartões da vitrine e duas referências do menu Cursos, totalizando 34 fichas limitadas a metadados.",
        "Ocorrências de participação não equivalem a pessoas distintas. O LíderCast 433 mantém versões separadas.",
        "5.193 tags apresentam diferença entre contagem informada pela API e vínculos observados no recorte. Ambas seguem preservadas no Lote 003.",
        "Edições identificadas, kits e ofertas não equivalem a obras.",
        "Os estados do Lote 007 são preservados e os 31 vínculos do Lote 008 seguem candidatos."
    ], "rss_por_feed": dict(programs), "post_taxonomia_por_tipo": dict(taxonomy_rel)}


def compose_docs(v, reconciliation_data):
    docs = ROOT / "Documentação Lote 009"
    for note, source in (("00 - Governança/Guia para Luciano", "Guia para Luciano.md"),
                         ("00 - Governança/Continuidade técnica", "Continuidade técnica.md"),
                         ("17 - Pendências/Backlog da V3", "Backlog da V3.md")):
        content = (docs / source).read_text(encoding="utf-8")
        title, _, body = content.partition("\n")
        v.generate(note, title.removeprefix("# "), body)
    sources = []
    for r in read("../FONTES.json")["fontes"]:
        url = r.get("url")
        name = r.get("nome") or r.get("id")
        if isinstance(url, str) and url.startswith(("http://", "https://")):
            sources.append("- " + url_label(url, name))
        else:
            sources.append("- " + text(name))
    v.generate("00 - Governança/Fontes do acervo", "Fontes do acervo",
               "[[00 - Meu Acervo]] · [[Continuidade técnica]]\n\n"
               "O registro mestre está em `FONTES.json`, na pasta extraída ao lado do cofre. As fichas apontam à URL registrada na fonte."
               "\n\n" + "\n".join(sources))
    paragraphs = [
        "[[00 - Meu Acervo]] · [[Backlog da V3]]", "",
        "- **LíderCast 433.** Os dois registros continuam separados. Compare "
        + v.link("wp-cb-95380", "a versão do Portal") + " e "
        + v.link("rss-lc-0af27692-cb22-42b9-814e-b4e30124067a", "a versão do RSS") + ".",
        "- **Temas.** 2.792 unidades com temas candidatos e 8.303 com evidência temática insuficiente no Lote 007.",
        "- **Aplicações.** 31 vínculos candidatos e 55 pares pendentes. [[Explorar necessidades]]",
        "- **Direitos.** Confira o estado de acesso e a permissão de reutilização em cada ficha.",
        "- **Verificação das fontes.** YouTube e Premium mantêm os checkpoints para a V3."
    ]
    v.generate("17 - Pendências/Revisão e conflitos", "Revisão e conflitos", "\n".join(paragraphs))
    counts = reconciliation_data["contagens"]
    v.generate("00 - Governança/Contagens da V2", "Contagens da V2",
               "[[00 - Meu Acervo]] · [[Continuidade técnica]]\n\n" +
               f"Foram preservadas **{counts['manifestacoes']:,} manifestações** em **{counts['unidades']:,} unidades**.".replace(",", ".") +
               "\n\n" + "\n".join("- " + text(x) for x in reconciliation_data["dimensoes"]))


def manifest(v, graph, av, channel, tags, historical_tax, terms, directory):
    adjacency = defaultdict(list)
    entities = {n["id"]: {"tipo_grafo": n["tipo"], "nodo_grafo": True} for n in graph["nos"]}
    for e in graph["relacoes"]:
        adjacency[e["origem_id"]].append(e["id"])
        adjacency[e["destino_id"]].append(e["id"])
    indexes = {}
    for row in av["videos"] + av["referencias"]:
        indexes[row["id"]] = AUDIO
    for row in channel["itens"]:
        indexes.setdefault(row["id"], YT)
    for r in tags:
        indexes["tags:" + str(r["id_original"])] = WP_TAGS
    for kind in ("categories", "assuntos"):
        for r in historical_tax[kind]["termos"]:
            indexes[kind + ":" + str(r["id_original"])] = WP_TAX
    derived = {}
    for rec in v.records.values():
        for identifier, file in rec.get("origens", {}).items():
            derived[identifier] = {"arquivo_de_origem": file, "ficha_canonica_id": rec["id"]}
    output = []
    for key in sorted(set(entities) | set(v.locations)):
        meta = {**entities.get(key, {}), **derived.get(key, {})}
        row = v.records.get(key)
        if row:
            meta.update(arquivo_de_origem=row["fonte"], ficha_canonica_id=key)
        if key in terms:
            meta["origem_vocabulario"] = data_path(TAX if key.startswith(("area-", "macro-")) else VOC)
        if key in indexes:
            meta.setdefault("arquivo_de_origem", data_path(indexes[key]))
        note = v.locations.get(key)
        if not note and key.startswith("apl-008-"):
            need = "nec-" + key[-3:]
            note = v.locations.get(need)
            meta["ficha_canonica_id"] = need
            meta["arquivo_de_origem"] = data_path("Catálogo de necessidades humanas - Lote 008.json")
            meta["estado_representacao"] = "modelagem_apresentada_na_ficha_da_necessidade"
        if not note:
            meta.update(arquivo_de_origem=data_path(GRAPH), estado_representacao="somente_estruturado",
                        justificativa="Identificador auxiliar do grafo. O nó e suas relações permanecem pesquisáveis no grafo lógico com proveniência por aresta.")
        else:
            path, heading, title = note
            meta.update(ficha_markdown=path + ".md", secao=heading, titulo_exibicao=title)
            meta.setdefault("estado_representacao", "indice_segmentado" if heading else "ficha_markdown")
            if key in derived and derived[key]["ficha_canonica_id"] != key:
                meta["estado_representacao"] = "manifestacao_em_ficha_compartilhada"
            meta.setdefault("arquivo_de_origem", data_path(GRAPH))
        meta["id"] = key
        meta["relacoes_logicas_ids"] = adjacency.get(key, [])
        output.append(meta)
    return output


def dump(path, obj):
    write(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def main():
    parser = ArgumentParser()
    parser.add_argument("--vault", type=Path, default=ROOT / VAULT)
    parser.add_argument("--output", type=Path, default=DATA)
    args = parser.parse_args()
    v = Vault(args.vault.resolve())
    units = jsonl(MATRIX)
    originals, feeds = seed_aux(v)
    periods, podcast, written, premium, kinds = seed_units(v, originals, units)
    graph = read(GRAPH)
    pages = add_public_pages(v)
    books = add_bibliography(v)
    tax, terms = add_taxonomy(v)
    historical_tax, tags = add_historical_taxonomy(v)
    v.by_path = {r["path"]: key for key, r in v.records.items()}
    av, channel = add_audiovisual(v, units)
    directory, participation, episodes, people = add_people(v, graph)
    needs, applications = add_needs(v)
    taxonomy_navigation(v, tax, terms, units, applications)
    build_navigation(v, periods, podcast, written, premium, kinds, pages, books, directory, participation, episodes,
                     people, needs, applications)
    reconcile = reconciliation(units, originals, feeds, tags, historical_tax, read(BIB), av, directory, needs, applications, graph, terms)
    compose_docs(v, reconcile)
    relations_for_reading = {"documenta_uso_ou_atribuicao", "autor_do_livro_referenciado", "fonte_creditada_pelo_autor", "proposta_creditada", "entrevista"}
    for edge in graph["relacoes"]:
        if edge["tipo"] not in relations_for_reading:
            continue
        for left, right in (("origem_id", "destino_id"), ("destino_id", "origem_id")):
            location = v.locations.get(edge[left])
            host = v.records.get(v.by_path.get(location[0], edge[left])) if location else None
            if host is not None and edge[right] in v.locations:
                host.setdefault("arestas", []).append({"id": edge["id"], "alvo": edge[right], "tipo": edge["tipo"],
                                                     "estado": edge["estado_validacao_semantica"]})
    for rec in v.records.values():
        v.render(rec)
    config = v.root / ".obsidian" / "app.json"
    if not config.exists():
        dump(config, {"useMarkdownLinks": False, "newLinkFormat": "shortest", "alwaysUpdateLinks": True})
    output = manifest(v, graph, av, channel, tags, historical_tax, terms, directory)
    write(args.output / "Manifesto de representação - Lote 009.jsonl",
          "".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n" for r in output))
    counts = Counter(row["estado_representacao"] for row in output)
    reconcile["representacao"] = dict(counts)
    reconcile["notas_ficha"] = len(v.records)
    reconcile["notas_markdown"] = sum(1 for _ in v.root.rglob("*.md"))
    dump(args.output / "Reconciliação da baseline - Lote 009.json", reconcile)
    print(json.dumps({"fichas": len(v.records), "notas_markdown": reconcile["notas_markdown"],
                      "representacao": dict(counts), "diferencas_baseline": reconcile["diferencas"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()

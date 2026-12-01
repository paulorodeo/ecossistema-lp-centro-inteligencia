"""Valida a entrega, inclusive links, baseline, grafo e caminhos portáveis."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path, PureWindowsPath
from tempfile import TemporaryDirectory
import json
import re
import unicodedata

import yaml

from materializar_lote_009 import DATA, END, GRAPH, MATRIX, ROOT, START, VAULT, Vault, data_path, read


def records(path):
    with path.open(encoding="utf-8") as stream:
        yield from map(json.loads, stream)


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def verify_paths(root):
    names = set()
    longest = 0
    for path in root.rglob("*"):
        if "__pycache__" in path.parts:
            continue
        relative = path.relative_to(root).as_posix()
        assert not path.is_symlink(), relative
        check = unicodedata.normalize("NFC", relative).casefold()
        assert check not in names, relative
        names.add(check)
        for part in path.relative_to(root).parts:
            assert not re.search(r'[<>:"\\|?*\x00-\x1f]', part) and not part.endswith((" ", ".")), relative
            assert not PureWindowsPath(part).is_reserved(), relative
        longest = max(longest, len(relative.encode("utf-16-le")) // 2)
    assert longest <= 180, longest
    return longest


def check_notes(vault):
    notes = {p.relative_to(vault).with_suffix("").as_posix(): p.read_text(encoding="utf-8")
             for p in vault.rglob("*.md")}
    names = defaultdict(list)
    headings = {}
    yaml_notes = 0
    link_count = 0
    yaml_ids = set()
    for path, content in notes.items():
        names[path.rsplit("/", 1)[-1]].append(path)
        headings[path] = set(re.findall(r"(?m)^#{1,6}\s+(.+?)\s*$", content))
        assert content.count(START) == content.count(END) <= 1, path
        if content.startswith("---\n"):
            front_matter = yaml.load(content.split("---\n", 2)[1], Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))
            assert isinstance(front_matter, dict), path
            if key := front_matter.get("id"):
                assert key not in yaml_ids, (path, key)
                yaml_ids.add(key)
            yaml_notes += 1
    for path, content in notes.items():
        for token in re.findall(r"\[\[([^\[\]\n]+)\]\]", content):
            target, _, anchor = token.replace("\\|", "|").split("|", 1)[0].partition("#")
            if target not in notes:
                candidates = names[target]
                assert len(candidates) == 1, (path, token, candidates)
                target = candidates[0]
            assert not anchor or anchor in headings[target], (path, target, anchor)
            link_count += 1
    assert len([p for p in vault.iterdir() if p.is_dir() and re.match(r"^\d\d - ", p.name)]) == 18
    assert (vault / ".obsidian" / "app.json").is_file()
    front = notes["00 - Meu Acervo"]
    assert front.index(START) < front.index("Índice das 18 áreas")
    return notes, headings, {"notas": len(notes), "frontmatters": yaml_notes, "wikilinks": link_count}


def verify_manifest(root, notes, headings):
    data = root / DATA.name
    manifest = list(records(data / "Manifesto de representação - Lote 009.jsonl"))
    by_id = {row["id"]: row for row in manifest}
    assert len(by_id) == len(manifest)
    stats = Counter()
    for row in manifest:
        key = row["id"]
        assert (root / row["arquivo_de_origem"]).is_file(), key
        note = row.get("ficha_markdown")
        flag = row["estado_representacao"]
        stats[flag] += 1
        if not note:
            assert flag == "somente_estruturado" and row["justificativa"]
            continue
        path = note.removesuffix(".md")
        assert path in notes, key
        if row["secao"]:
            assert row["secao"] in headings[path], key
        if flag == "manifestacao_em_ficha_compartilhada":
            assert row["ficha_canonica_id"] in by_id and key in notes[path]
    rows = list(records(data / MATRIX))
    seen = set()
    for row in rows:
        unit = by_id[row["id"]]
        assert unit["ficha_markdown"] in notes or unit["ficha_markdown"].removesuffix(".md") in notes
        for m in row["manifestacoes"]:
            mid = m["id"]
            assert mid not in seen and by_id[mid]["ficha_markdown"] == unit["ficha_markdown"], mid
            if m["natureza_editorial"] == "episodio_podcast":
                assert m["id"] in notes[unit["ficha_markdown"].removesuffix(".md")]
            seen.add(mid)
    assert len(seen) == 14731 and len(rows) == 11192
    directory = json.loads((data / "Diretório LíderCast revisado - Lote 006.json").read_text(encoding="utf-8"))
    occurrences = [r["id"] for ep in directory["episodios"] for r in ep["participacoes"]]
    assert len(occurrences) == len(set(occurrences)) == 443
    assert all(by_id[key]["estado_representacao"] == "ficha_markdown" for key in occurrences)
    a, b = by_id["wp-cb-95380"], by_id["rss-lc-0af27692-cb22-42b9-814e-b4e30124067a"]
    assert a["ficha_markdown"] != b["ficha_markdown"]
    assert len([r for r in manifest if r["id"].startswith("tags:")]) == 6476
    graph = json.loads((data / GRAPH).read_text(encoding="utf-8"))
    assert all(row["id"] in by_id for row in graph["nos"])
    expected = defaultdict(set)
    for edge in graph["relacoes"]:
        for key in (edge["origem_id"], edge["destino_id"]):
            expected[key].add(edge["id"])
    assert all(set(row["relacoes_logicas_ids"]) == expected[row["id"]] for row in manifest)
    assert len(graph["nos"]) == 8114 and len(graph["relacoes"]) == 10336
    return {"registros_manifesto": len(manifest), "estados_representacao": dict(stats)}


def check_manual():
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        v = Vault(folder)
        v.generate("teste", "Exemplo", "Texto um", {"id": "exemplo"})
        path = folder / "teste.md"
        data = path.read_text(encoding="utf-8").replace('id: "exemplo"', 'id: "exemplo"\nnota_manual: "preservar"\n# LOTE 009: fim propriedades\npropriedade_manual: "sim"').replace('nota_manual: "preservar"\n# LOTE 009: fim propriedades\npropriedade_manual: "sim"\n# LOTE 009: fim propriedades', '# LOTE 009: fim propriedades\npropriedade_manual: "sim"')
        path.write_text(data + "\nObservação manuscrita.\n", encoding="utf-8")
        v.generate("teste", "Exemplo", "Texto dois", {"id": "exemplo"})
        output = path.read_text(encoding="utf-8")
        assert "Observação manuscrita." in output and 'propriedade_manual: "sim"' in output
        assert "Texto dois" in output and "Texto um" not in output
        old_stat = path.stat().st_mtime_ns
        v.generate("teste", "Exemplo", "Texto dois", {"id": "exemplo"})
        assert sha(path) == sha256(output.encode()).hexdigest() and path.stat().st_mtime_ns == old_stat


def verify(root):
    notes, headings, result = check_notes(root / VAULT)
    result.update(verify_manifest(root, notes, headings))
    data = root / DATA.name
    baseline = json.loads((data / "Checkpoints - Lote 008.json").read_text(encoding="utf-8"))["sha256_baseline"]
    for filename, digest in baseline.items():
        file = root / filename
        if filename.startswith(VAULT + "/"):
            file = root / "Cofre histórico Lotes 001 a 008" / Path(filename).relative_to(VAULT)
        assert sha(file) == digest, filename
    result["arquivos_baseline_sha256"] = len(baseline)
    result["maior_caminho_relativo_windows"] = verify_paths(root)
    for path in data.rglob("*.yaml"):
        assert isinstance(yaml.safe_load(path.read_text(encoding="utf-8")), dict), path.name
    result["yaml_inventarios"] = sum(1 for _ in data.rglob("*.yaml"))
    for path in data.rglob("*.json"):
        json.loads(path.read_text(encoding="utf-8"))
    for path in data.rglob("*.jsonl"):
        assert all(isinstance(row, dict) for row in records(path)), path
    reconcile = json.loads((data / "Reconciliação da baseline - Lote 009.json").read_text(encoding="utf-8"))
    assert not reconcile["diferencas"], reconcile["diferencas"]
    check_manual()
    return {"estado": "testes_de_entrega_aprovados", **result, "nota_manual_preservada": True}


def main():
    parser = ArgumentParser()
    parser.add_argument("--raiz", type=Path, default=ROOT)
    args = parser.parse_args()
    print(json.dumps(verify(args.raiz.resolve()), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

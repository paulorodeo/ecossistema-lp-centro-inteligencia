"""Cria e confere o ZIP portátil do Lote 009."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
import json
import os
import shutil

from materializar_lote_009 import VAULT
from verificar_lote_009 import verify


def package(root, output):
    assert output.parent.is_dir() and not output.is_relative_to(root)
    assert not output.exists(), output
    paths = [p for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"]
    paths.sort(key=lambda path: path.relative_to(root).as_posix())
    with NamedTemporaryFile(dir=output.parent, suffix=".tmp", delete=False) as handle:
        temporary = Path(handle.name)
    try:
        with ZipFile(temporary, "w", compression=ZIP_DEFLATED, compresslevel=6) as archive:
            for path in paths:
                name = path.relative_to(root).as_posix()
                assert not path.is_symlink()
                info = ZipInfo(name, (2026, 12, 1, 0, 0, 0))
                info.compress_type = ZIP_DEFLATED
                info.create_system = 0
                with archive.open(info, "w") as target, path.open("rb") as source:
                    shutil.copyfileobj(source, target)
        with TemporaryDirectory() as folder:
            dest = Path(folder)
            with ZipFile(temporary) as archive:
                assert archive.testzip() is None
                assert archive.namelist() == [p.relative_to(root).as_posix() for p in paths]
                archive.extractall(dest)
            for original in paths:
                unpacked = dest / original.relative_to(root)
                assert sha256(original.read_bytes()).digest() == sha256(unpacked.read_bytes()).digest()
            result = verify(dest)
        os.replace(temporary, output)
    finally:
        if temporary.exists():
            temporary.unlink()
    digest = sha256(output.read_bytes()).hexdigest()
    with output.with_suffix(".sha256").open("x", encoding="utf-8") as checksum:
        checksum.write(f"{digest}  {output.name}\n")
    return {"arquivo": output.name, "bytes": output.stat().st_size, "arquivos_extraidos": len(paths),
            "sha256": digest, "validacao_cofre_extraido": result}


def main():
    parser = ArgumentParser()
    parser.add_argument("--raiz", required=True, type=Path)
    parser.add_argument("--zip", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(package(args.raiz.resolve(), args.zip.resolve()), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

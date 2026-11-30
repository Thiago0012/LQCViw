"""Cria o kit de teste do Ubuntu a partir da revisão Git e da wheel conferida."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
import tomllib
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destino", type=Path)
    args = parser.parse_args()
    version = tomllib.loads((ROOT / "starter/pyproject.toml").read_text())["project"]["version"]
    title = f"LQCViw-{version}-Ubuntu-24.04-x86_64"
    wheel, = (ROOT / "packaging/wheels").glob("lqcviw-*.whl")
    if wheel.name != f"lqcviw-{version}-py3-none-any.whl":
        raise ValueError("a versão da wheel difere do projeto")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    names = [
        "packaging/instalar-ubuntu.sh", "packaging/requirements-linux-cp312-x86_64.txt",
        "packaging/sbom.cdx.json", "packaging/wheels/SHA256SUMS", str(wheel.relative_to(ROOT)),
        "THIRD_PARTY_NOTICES", "starter/examples/water.xyz", "docs/COVERAGE.md",
        "docs/VALIDACAO.md", f"docs/MELHORIAS-{version}.md", f"docs/img/interface-{version}.png",
    ]
    for extra in ("docs/img/comparacao-0.1.0.dev10.png", "docs/MATRIZ_ABP.md", "docs/OPERACOES_DEV8.md", f"docs/img/coordenacao-{version}.png", f"docs/img/editor-{version}.png"):
        if (ROOT / extra).is_file():
            names.append(extra)
    files = {name: (ROOT / name).read_bytes() for name in names}
    for name in ("abrir.sh", "instalar.sh", "LEIA-ME.txt"):
        files[name] = (ROOT / "packaging/kit-ubuntu" / name).read_bytes()
    files["REVISAO.txt"] = (commit + "\n").encode()
    args.destino.mkdir(parents=True, exist_ok=True)
    archive = args.destino / (title + ".zip")
    with ZipFile(archive, "w") as output:
        for name, content in sorted(files.items()):
            entry = ZipInfo(title + "/" + name, date_time=(2026, 1, 1, 0, 0, 0))
            entry.compress_type = ZIP_DEFLATED
            entry.external_attr = (0o100755 if name.endswith(".sh") else 0o100644) << 16
            output.writestr(entry, content)
    digest = sha256(archive.read_bytes()).hexdigest()
    (args.destino / f"SHA256_LQCViw_{version}.txt").write_text(f"{digest}  {archive.name}\n")
    print(f"{archive.name}  {digest}")


if __name__ == "__main__":
    main()

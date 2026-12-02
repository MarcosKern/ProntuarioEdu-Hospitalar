"""Mostra a distribuição dos arquivos rastreados e links Markdown locais ausentes."""

import argparse
import os
import re
import subprocess
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
LINK = re.compile(r"\[[^\]\n]*\]\((<[^>\n]+>|[^()\s]+)\)")
NON_RELATIVE = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|/|#)", re.IGNORECASE)


def git(*args, cwd=None):
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, stdout=subprocess.PIPE
    ).stdout


def markdown_links(content):
    fence = ""
    for number, line in enumerate(content.splitlines(), 1):
        marker = FENCE.match(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
            continue
        if marker:
            fence = marker[1]
            continue
        for match in LINK.finditer(line):
            target = match[1].strip("<>")
            if target and not NON_RELATIVE.match(target):
                path = re.split(r"[#?]", target, maxsplit=1)[0]
                if path:
                    yield number, target, unquote(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", help="Leia um commit Git em vez da área de trabalho.")
    args = parser.parse_args()
    root = Path(os.fsdecode(git("rev-parse", "--show-toplevel").rstrip(b"\n")))
    ref = None
    if args.ref:
        ref = (
            git(
                "rev-parse",
                "--verify",
                "--end-of-options",
                f"{args.ref}^{{commit}}",
                cwd=root,
            )
            .decode()
            .strip()
        )
    listing = ("ls-tree", "-r", "--name-only", "-z", ref) if ref else ("ls-files", "-z")
    files = [
        Path(os.fsdecode(entry))
        for entry in git(*listing, cwd=root).split(b"\0")
        if entry
    ]
    destinations = set(files)
    destinations.update(parent for path in files for parent in path.parents)
    areas = Counter(
        path.parts[0] if len(path.parts) > 1 else "(raiz)" for path in files
    )
    python_paths = [path for path in files if path.suffix == ".py"]
    docs = [path for path in files if path.suffix.lower() == ".md"]
    print(f"Fonte: {ref or 'área de trabalho'}")
    print(
        f"{len(files)} arquivos rastreados · {len(python_paths)} Python · {len(docs)} Markdown"
    )
    for area, count in sorted(areas.items()):
        print(f"  {area}: {count}")

    problems = 0
    for doc in docs:
        source = root / doc
        if ref:
            content = git("show", f"{ref}:{doc.as_posix()}", cwd=root).decode("utf-8")
        elif source.is_symlink() or not source.is_file():
            print(f"{doc}: documento ausente ou link simbólico")
            problems += 1
            continue
        else:
            content = source.read_text(encoding="utf-8")
        for number, link, path in markdown_links(content):
            if ref:
                valid = Path(os.path.normpath(doc.parent / path)) in destinations
            else:
                target = (source.parent / path).resolve()
                valid = target.is_relative_to(root) and target.exists()
            if not valid:
                print(f"{doc}:{number}: destino local inválido: {link}")
                problems += 1
    print(f"Markdown: {problems} ocorrência(s).")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())

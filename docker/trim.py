#!/usr/bin/env python3
"""TeX Live のインストールから，指定したパッケージ（と依存）のファイルだけを取り出す.

Dockerfile の最初の段（Island of TeX の full のイメージ）で動かす．packages.txt に書いた
パッケージから texlive.tlpdb の depend をたどり，それらの runfiles と，このマシンの
アーキテクチャの binfiles を，同じパスのまま出力先にコピーする．texlive.tlpdb は残した
パッケージだけに絞って書き出すので，tlmgr info --only-installed は残したものだけを出す．

texmf-var からは，LuaTeX のフォーマット，フォントのマップ，言語の設定を持ってくる（full を
作ったときに生成されたものをそのまま使う）．ls-R は次の段で作り直す．

使い方: python3 trim.py packages.txt 出力先
"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

# texmf-var から持ってくるもの（ほかのエンジンのフォーマットや ConTeXt のキャッシュは持ってこない）
TEXMF_VAR = [
    "web2c/luatex",
    "web2c/luahbtex",
    "fonts/map",
    "fonts/conf",
    "tex/generic/config",
]
# インストールの直下にあって，どのパッケージにも属さないもの
TOP_FILES = ["texmf.cnf", "texmfcnf.lua", "release-texlive.txt", "LICENSE.TL", "LICENSE.CTAN"]


def read_tlpdb(path: Path) -> dict[str, list[str]]:
    """パッケージ名 → tlpdb の行（空行で区切られたかたまり）."""
    blocks: dict[str, list[str]] = {}
    cur: list[str] | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line:
            cur = None
        elif line.startswith("name "):
            cur = blocks.setdefault(line[5:], [])
            cur.append(line)
        elif cur is not None:
            cur.append(line)
    return blocks


def closure(blocks: dict[str, list[str]], seeds: list[str], arch: str) -> set[str]:
    keep: set[str] = set()
    stack = list(seeds)
    while stack:
        name = stack.pop().replace(".ARCH", "." + arch)
        if name in keep:
            continue
        if name not in blocks:
            if not name.endswith("." + arch):  # バイナリのないパッケージは .ARCH を持たない
                sys.exit(f"trim.py: パッケージ {name} が texlive.tlpdb にない")
            continue
        keep.add(name)
        stack += [line[7:] for line in blocks[name] if line.startswith("depend ")]
        if not name.endswith("." + arch):
            stack.append(name + ".ARCH")
    return keep


def files_of(block: list[str]) -> list[str]:
    out: list[str] = []
    take = False
    for line in block:
        if line.startswith(" "):
            if take:
                out.append(line.split()[0])
        else:
            take = line.startswith(("runfiles", "binfiles"))
    return out


def copy(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.is_dir() and not src.is_symlink():
        shutil.copytree(src, dst, symlinks=True, dirs_exist_ok=True)
    else:
        shutil.copy2(src, dst, follow_symlinks=False)


def main() -> int:
    packages_txt, out = Path(sys.argv[1]), Path(sys.argv[2])
    (root,) = Path("/usr/local/texlive").glob("20*")
    (arch,) = [p.name for p in (root / "bin").iterdir()]
    blocks = read_tlpdb(root / "tlpkg/texlive.tlpdb")

    seeds = []
    for line in packages_txt.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            seeds += line.split()
    # 00texlive.* はインストールの設定（tlmgr が読む）
    keep = closure(blocks, seeds, arch) | {n for n in blocks if n.startswith("00texlive.")}

    dest = out / root.relative_to("/")
    n = 0
    for name in sorted(keep):
        for f in files_of(blocks[name]):
            src = root / f
            if src.exists():  # 指す先のないリンク（入っていない文書への man など）は除く
                copy(src, dest / f)
                n += 1
    for f in TOP_FILES:
        if (root / f).exists():
            copy(root / f, dest / f)
    for d in TEXMF_VAR:
        copy(root / "texmf-var" / d, dest / "texmf-var" / d)
    (dest / "texmf-config").mkdir(parents=True, exist_ok=True)

    tlpdb = dest / "tlpkg/texlive.tlpdb"
    tlpdb.parent.mkdir(parents=True, exist_ok=True)
    tlpdb.write_text("".join("\n".join(blocks[k]) + "\n\n" for k in blocks if k in keep), encoding="utf-8")
    print(f"trim.py: {len(keep)} パッケージ，{n} ファイル", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())

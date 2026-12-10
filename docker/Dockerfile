# 本のビルドに使う TeX のイメージ．
#
# Island of TeX の TeX Live（full）から，packages.txt のパッケージのファイルだけを取り出して，
# 小さい Debian の上に置く．TeX のファイルは full のイメージのものをそのまま使うので，
# 取得元と版は full と同じで，イメージだけが小さくなる（full の 2.8GB に対して数百 MB）．
# 元のイメージと Debian はダイジェストで固定する．作り方と更新の手順は docs/texlive.md．

FROM registry.gitlab.com/islandoftex/images/texlive:TL2026-2026-11-01-full@sha256:07e8062637249c4f780ca59f42cc2ed592bc2dc1db4320769406aee3f98aa70e AS full
COPY trim.py packages.txt /tmp/
RUN python3 /tmp/trim.py /tmp/packages.txt /out

FROM debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0
# perl は latexmk，python3 は整合性チェック，poppler-utils は scripts/pdfdiff.py，ghostscript は
# EPS の図の変換（epstopdf）と dvisvgm，zip は tex4ebook が EPUB をまとめるのに，tidy は tex4ebook が
# 目次（NCX）と content.opf を整えるのに，make と git は devcontainer の中で make を動かすのに使う
RUN apt-get update \
  && apt-get install -y --no-install-recommends perl python3 poppler-utils ghostscript zip tidy make git ca-certificates \
  && rm -rf /var/lib/apt/lists/*
COPY --from=full /out/ /
# full と同じく，TeX のコマンドを PATH の通った所に置き，ls-R を作る
RUN ln -s /usr/local/texlive/20*/bin/*/* /usr/local/bin/ \
  && mktexlsr \
  && useradd -m -s /bin/bash texlive
ENV LANG=C.UTF-8 LC_ALL=C.UTF-8
WORKDIR /workdir

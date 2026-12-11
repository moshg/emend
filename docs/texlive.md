# TeX の実行環境

## ビルドの仕組み

LuaLaTeX を Docker で動かす（クラスは本ごとに決める．見本の本は `ltjsbook`．`emend.sty` には `ltjsbook` のときだけ効く補正がある）．TeX をホストに入れる必要はない（ホストに要るのは Docker，`make`，`python3`，`git`）．`make` は本のリポジトリのルートで `common/scripts/tex latexmk …` を実行し，`common/scripts/tex` が本のリポジトリを含む作業ツリーをコンテナにマウントして，その中の `tex/` で latexmk を動かす．`tex/latexmkrc` が読む `common/tex/latexmkrc` が，`common/tex/`（`emend.sty` のある場所）を TeX の探索パスに足す．

- TeX は emend の TeX のイメージ（`ghcr.io/moshg/emend/texlive`．中身は TeX Live 2026．「TeX のイメージ」を参照）で，`devcontainer/Dockerfile` の `FROM` でタグとダイジェストを固定している（`scripts/tex` もそこから読む）．手元でも GitHub Actions でも同じ TeX が動く．最初の `make` でイメージ（約 0.5GB，展開後は約 1GB）が自動で取得される．
- `make -j2 -O` で 2 つの版を並列にビルドできる（CI はそうしている．`-O` は 2 つのログが混ざらないようにする）．フォント名のデータベースは，両方のビルドの前に一度だけ作る．
- フォントのキャッシュを `tex/build/texmf-cache/` に残しているので，変更のないときの `make` はすぐ終わる．章のファイルを新しく置いたときは，`latexmkrc` がファイルの一覧の変化に気づいてビルドし直す．
- コンテナは呼び出したユーザーの権限で動くので，Linux でも `tex/build/` の所有者が root にならない．rootless の Docker や Podman では，コンテナから `tex/` に書き込めないことがある．
- Docker が使えないとき（`TEX_LOCAL=1` を付けたとき，または Docker のデーモンに接続できないとき）は，ホストの TeX で実行する．devcontainer の中ではこれで，イメージの TeX がそのまま動く．devcontainer の外のホストの TeX には LuaLaTeX と luatexja が要り，バージョンが固定のものと違うと，レイアウトが CI の PDF と少し変わることがある．
- `TEX_IMAGE=<イメージ>` を付けると，固定したものの代わりにそのイメージで動かす（イメージを作り直したときの見比べに使う）．

## devcontainer

TeX のイメージは devcontainer としても使える（VS Code の Dev Containers や GitHub Codespaces）．中には TeX のほかに `make`，`python3`，`git`，Poppler（`scripts/pdfdiff.py` が使う）が入っていて，Docker なしで `make` が動く．本のリポジトリに `.devcontainer/devcontainer.json` を次のように置く（`devcontainer/Dockerfile` は `scripts/tex` が使うのと同じイメージ）．

```json
{
  "name": "book",
  "build": { "dockerfile": "../common/devcontainer/Dockerfile" },
  "initializeCommand": "git submodule update --init",
  "containerEnv": { "TEX_LOCAL": "1" },
  "remoteUser": "texlive"
}
```

### Podman

Docker の代わりに Podman でもよい（`scripts/tex` は `docker` コマンドを呼ぶので，`podman-docker` を入れるなどして `docker` で Podman が動くようにしておく）．ただし Podman では Ctrl-C で止めても LuaLaTeX が最後まで動き続け，`make` が戻ったあとも `tex/build/` に書き込むことがある（`scripts/tex` の `--init` が Docker では tini だが，Podman の init（catatonit）はシグナルを直接の子プロセスにしか送らないため）．中断したら LuaLaTeX が終わるのを待つか，`docker ps` で見つけたコンテナを `docker stop` してから `make` し直す．

## TeX のイメージ

`docker/Dockerfile` が作る．[Island of TeX](https://gitlab.com/islandoftex/images/texlive) の TeX Live のイメージ（`registry.gitlab.com/islandoftex/images/texlive` の full．日付つきのタグとダイジェストで固定）から，`docker/packages.txt` に書いたパッケージと，その依存のファイルだけを `docker/trim.py` で取り出し，Debian（`debian:trixie-slim`．ダイジェストで固定）の上に置く．

- TeX のファイルは full のイメージのものをそのまま使う（LuaLaTeX のフォーマットも full を作ったときのもの）．`packages.txt` のパッケージだけで組める本なら，full のイメージを直接使うのと同じ PDF ができる．イメージは full の約 2.8GB に対して約 0.5GB になる．
- tex4ht と，それを動かす `make4ht`，`tex4ebook`，図や数式を SVG にする dvisvgm も入っていて（取り込んだ PDF や EPS の図は ghostscript で PNG にする），HTML や EPUB もこのイメージで作れる（EPUB をまとめる `zip` と，目次などを整える `tidy` も入れている）．ただし `make4ht -l`，`tex4ebook -l` のように LuaLaTeX（DVI を出す dvilualatex）で動かす（`-l` を付けないと pdfTeX で動くが，このイメージには pdfTeX のフォーマットがない）．また tex4ht は luatexja を読み込ませないので，`ltjsbook` などの luatexja のクラスの本は，そのクラスの代わりを用意しないと組めない．
- full にあって，このイメージにないもの: `packages.txt` にないパッケージ，日本語と英語のほかの言語のハイフネーションのパターン（babel でほかの言語を使うなら，その `hyph-…` か `collection-lang…` を足す），OS のフォント．
- `docker/` を変えて push すると（PR のブランチでもよい），GitHub Actions の「TeX image」が amd64 と arm64 のイメージを作って GHCR に置く．タグは `docker/` の git のツリーのハッシュの先頭 12 文字で，同じタグのイメージが既にあれば作り直さない．ジョブのまとめ（Summary）に `image=…@sha256:…` が出るので，それを `devcontainer/Dockerfile` の `FROM` に書く．CI（`tex-image-pinned`）は，それが今の `docker/` のタグを指していることを検査する．
- GHCR のパッケージ（`emend/texlive`）は公開にしておく（非公開だと，本のリポジトリの CI と手元から取得できない）．

### パッケージを足す

ビルドが「`! LaTeX Error: File `….sty' not found.`」で止まったら，そのファイルを持つ TeX Live のパッケージを `docker/packages.txt` に足す（パッケージの名前は `tlmgr search --global --file /….sty` で分かる）．push して，できたイメージを上のとおり固定する．

## TeX Live の更新

Island of TeX は TeX Live のイメージを毎週，日付つきのタグ（`TL2026-2026-11-01-full` など）で出している．更新するときは次のようにする．

1. 新しいタグのダイジェストを `docker buildx imagetools inspect registry.gitlab.com/islandoftex/images/texlive:<タグ>` の `Digest` で調べる（Podman の環境では `skopeo inspect --no-tags --format '{{.Digest}}' docker://registry.gitlab.com/islandoftex/images/texlive:<タグ>` で同じ値が得られる）．Debian も更新するなら，`debian:trixie-slim` のダイジェストも同じように調べる．
2. `docker/Dockerfile` の `FROM` のタグとダイジェストを書き換えて push し，できたイメージを「TeX のイメージ」のとおり `devcontainer/Dockerfile` に書く．
3. 見本の本（`example/`）と，各本で，更新の前と後に `make` した `pdf/*.pdf` を `common/scripts/pdfdiff.py 前.pdf 後.pdf` で見比べる．TeX Live のバージョンが変わるとレイアウトが変わることがある．
4. 違いが出たら，意図しない違いでないかを画像で確かめる．本ごとの sty で補う必要があるなら，emend の `CHANGELOG.md` にそう書く．

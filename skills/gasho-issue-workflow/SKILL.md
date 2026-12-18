---
name: gasho-issue-workflow
description: GitHub の Issue を作り、worktree を切って、Gasho のセッションに実装を任せる。「Issue を作って Gasho に実装させて」「worktree を切って別セッションで実装して」と頼まれたときに使う。
---

# Issue を作り、worktree の Gasho セッションに実装させる

呼び出し元（Claude Code でも Codex でも）は、Issue の作成、worktree の準備、指示、確認を担当し、自分では実装しない。順番は Issue → worktree → Gasho セッション。

- このスキルで許可されるのは Issue の作成と worker の起動まで。push と PR 作成は利用者が頼んだときだけ行う。マージはしない。
- worktree の作業に、Agent ツールの `isolation: "worktree"` や `EnterWorktree` は使わない。Gasho の画面から見守れなくなる。
- `gh`、`git`、`gasho-daemon` がサンドボックスに拒まれたら、外で実行する承認を求める。
- リポジトリの `AGENTS.md`、`CLAUDE.md`、開発の手引きに決まりがあれば、そちらを優先する。

## 1. Issue を作る

利用者が既存の Issue 番号を示したら、作らずに `gh issue view <番号>` で読んで次へ進む。

1. コードを読み、`gh issue list --state open --search "<要点>"` で重複を確かめる。似た Issue があれば、利用者に確かめる。
2. 本文に、背景、やること、完了条件（実行できるコマンドや確かめ方）、やらないことを書く。`.github/ISSUE_TEMPLATE` があれば従う。完了条件や仕様を決められないときは、作る前に利用者に聞く。
3. 本文を一時ファイルに書いて作成する。

```sh
gh issue create --title "<タイトル>" --body-file <本文ファイル>
```

出力の URL の末尾が Issue 番号。依頼が独立した複数の作業なら、Issue を分け、1 Issue = 1 branch = 1 worktree = 1 セッションにする。同じファイルを触るものは並行させない。

## 2. worktree を作る

```sh
gh repo view --json defaultBranchRef -q .defaultBranchRef.name
git -C <Repo> fetch origin
git -C <Repo> worktree add -b feat/<issue>-<slug> <Repo>-worktrees/<issue>-<slug> origin/<既定ブランチ>
```

同じ名前の branch やフォルダーがあれば、上書きせず利用者に確かめる。依存関係が要るならここで入れる。

Rust のリポジトリ（`Cargo.toml` がある）では、worktree を置いたフォルダーに `.cargo/config.toml` が無ければ作り、`[build] target-dir` に本体の `target` の絶対パスを書く。worktree ごとに `target/` を作ると 1 つ 7〜34 GB になり、ディスクを使い切る。リポジトリの外に置くので git の差分には出ない。

```toml
[build]
target-dir = "<Repo の絶対パス>/target"
```

## 3. 指示文を書く

一時ファイルに次を書く。

- Issue 番号と、本文の読み方（`gh issue view <番号>`）
- 作業フォルダーと branch。元のリポジトリでは作業しない
- 完了条件と、実行する確認コマンド。依存関係を入れた場合は「済み」
- 最小の変更にする、依存を増やさない、マージしない、迷う判断は止めて聞く
- 利用者の言語とコミットの決まり
- 終わったら commit し、変更点、実行した確認、未確認の点を報告する
- push と PR 作成の可否。PR を作る場合は、本文に上の報告内容と `Closes #<番号>` を書く
- 呼び出し元が Claude Code で worker も Claude の場合は、SendMessage で呼び出し元に報告する

## 4. Gasho セッションを起動する

```sh
GD="node ${GASHO_DAEMON_HOME:-${XDG_DATA_HOME:-$HOME/.local/share}/gasho/daemon}/current/node_modules/@4rtofl/gasho-daemon/lib/cli.js"
command -v gasho-daemon >/dev/null && GD=gasho-daemon
$GD session launch --cwd <Repo>-worktrees/<issue>-<slug> --name <issue>-<slug> --agent <claude|codex> --trust --prompt-file <指示文>
```

- `--agent` は利用者の指定に従う。指定がなければ呼び出し元と同じにする。
- `--trust` は、いま自分で作った worktree にだけ使う。`--dangerously-skip-permissions` などの無確認の指定は付けない。
- 引数なしで CLI を実行しない（daemon を起動しようとする）。daemon に接続できないときは、自分で起動や更新をせず利用者に伝える。
- 出力の JSON の `name` を以後の宛先にする。`warning` があれば利用者に伝える。

## 5. 見守って確認する

```sh
$GD session list --json
$GD session send <name> --file <追加の指示>
```

- 起動したら、Issue の URL、セッション名、worktree、branch を利用者に伝える。
- 完了は、worker の報告か、間隔を空けた `session list` の状態で確かめる。返答が読めず待機になったら、差分を見たうえで Gasho の画面の確認を利用者に頼む。
- worker の「完了」は信用せず、`git -C <worktree> log` と `git -C <worktree> diff origin/<既定ブランチ>...HEAD` を読み、完了条件のコマンドを自分で実行する。問題は同じセッションに直させる。
- 最後に、Issue、変更点、実行した確認、未解決の点を報告する。

worktree とセッションは残す。片付けを頼まれたら、`git worktree remove` ではなく `$GD worktree remove <フォルダー>` を使う。

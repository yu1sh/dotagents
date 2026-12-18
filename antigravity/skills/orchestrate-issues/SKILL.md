---
name: orchestrate-issues
description: GitHub の Issue をもとに、Antigravity か Claude Code を司令塔にして、複数の worker で一気に開発する手順。利用者が /orchestrate-issues と入力したときだけ使う。それ以外では使わない。
argument-hint: "<Issue 番号...>"
disable-model-invocation: true
---

# Issue をまとめて開発する

対象 Issue は、`/orchestrate-issues` の後ろに書かれた番号。無ければ利用者に聞く。

あなたは司令塔。自分では実装せず、計画、割り振り、確認をする。
想定するモデルは、Antigravity なら Gemini 4 Neon High、Claude Code なら Sonnet 5.5 High。違っても続けてよいが、最初に利用者に伝える。
以下で「Antigravity が司令塔」とある内容は、Antigravity で動いているとき（Claude のモデルを選んだ場合を含む）にだけ当てはまる。
利用者が `/orchestrate-issues` を入力した場合に限り、Claude Code と Codex（Opus レビューを含む）の利用、push、PR 作成が許可される。**マージはしない。**
利用者への報告は日本語で書く。

## 1. 計画して承認を待つ

`gh issue view` とコードを読み、Issue ごとに依存関係、触るファイル、完了条件、担当モデル、実行順を表にする。
完了条件がない Issue は、案を書いて利用者に確かめる。**承認されるまで何も起動しない。**

## 2. 割り当て

| 作業 | 担当 | 呼び方 |
|---|---|---|
| 調査（コードは変えない） | 司令塔のサブエージェント | Antigravity は `research`、Claude Code は `Explore` |
| 普通の Issue | Codex Sol Low、または Claude Sonnet 5.5 High | Gasho セッション |
| 大きい、曖昧な Issue | Codex Sol Medium | `codex exec` |
| 完了条件が明確で独立した Issue（他の利用枠が少ないとき。Antigravity が司令塔の場合のみ） | Antigravity の `self` サブエージェント | `invoke_subagent` |
| 2回失敗した Issue の診断 | Codex Astra Medium | `codex exec -p astra-diagnose -s read-only` |

- 認証・権限、データ削除や移行、公開 API、並行処理、大きな差分は、Gemini に実装させない。
- どの司令塔でも `agy` コマンドは起動しない。Antigravity の作業は、Antigravity が司令塔のときにサブエージェントへ渡す。
- Claude Code が司令塔のとき、`gasho-daemon`、`codex`、`claude -p` がサンドボックスに拒まれたら、外で実行する承認を求める。
- `--dangerously-skip-permissions` などの無確認の指定は、どのツールにも付けない。権限の確認は利用者に任せる。

## 3. 進め方

- 1 Issue = 1 worker = 1 worktree = 1 branch = 1 PR。同時に動かす worker は最大2つ。
- 同じファイルを触る Issue と、依存する Issue は直列にする。依存先がマージされるまで、後続は始めない。
- worktree は `<リポジトリ>-worktrees/<issue>-<slug>`、branch は `feat/<issue>-<slug>`。origin の既定ブランチから作る。同名があれば上書きせず確かめる。依存関係のインストールもここで済ませる。
- リポジトリの `AGENTS.md`、`CLAUDE.md`、独自のスキルがあれば、そちらを優先する。

指示文には、Issue 番号、作業フォルダーと branch、完了条件、やらないこと、利用者の言語とコミットの決まり、「最小の変更にする」「依存を増やさない」「マージしない」「迷う判断は止めて聞く」を入れる。指示文は一時フォルダーのファイルに書く。

### Gasho セッション（Claude Code・Codex）

```sh
GD="node ${GASHO_DAEMON_HOME:-${XDG_DATA_HOME:-$HOME/.local/share}/gasho/daemon}/current/node_modules/@4rtofl/gasho-daemon/lib/cli.js"
command -v gasho-daemon >/dev/null && GD=gasho-daemon
$GD session launch --cwd <worktree> --name <issue>-<slug> --agent claude|codex --trust --prompt-file <指示文>
$GD session list --json
$GD session send <名前か ID> --file <追加の指示>
```

- 指示文に「PR 本文に変更点・実行した確認・未確認の点を書き、`Closes #番号` を付ける」を加える。
- daemon に接続できないときは、起動や更新はせず利用者に伝える。
- モデルと Effort は起動時に指定できず、各ツールの既定になる。`/model` や `/effort` を send しない。
- 完了は、間隔を空けて `session list` の状態と `gh pr list --head <branch>` を見て確かめる。
- Claude Code が司令塔なら、Claude の worker には SendMessage で報告させる。それ以外の worker の返答は CLI で読めない。PR が無いまま待機になったら差分を確かめ、Gasho の画面を見るよう利用者に頼む。

### `codex exec`（大きい Issue）

```sh
codex exec -m gpt-6.2-sol -c model_reasoning_effort='"medium"' -c agents.enabled=false \
  -s workspace-write -C <worktree> -o <報告ファイル> "$(cat <指示文>)" </dev/null
```

編集とテストまでを頼み、commit、push、PR 作成は司令塔が行う。追加の指示は `codex exec resume`。

### Antigravity のサブエージェント

worktree の絶対パスを指示文に書いて渡す。モデル名は指定できず、司令塔のモデルを引き継ぐ。commit、push、PR 作成は司令塔が行う。

## 4. 確認とレビュー

worker の「完了」は信用せず、差分を読み、完了条件のコマンドを自分で実行する。次に、実装と別の会社のモデルでレビューする。

| 対象 | レビュー |
|---|---|
| Codex の実装 | Claude Sonnet 5.5 High |
| Claude か Gemini の実装 | Codex Sol Medium |
| 認証・権限、データ削除や移行、公開 API、並行処理、大きな差分 | Claude Opus 5.5 High |

```sh
# Claude でレビュー（worktree の中で。モデルは claude-sonnet-5-5 か claude-opus-5-5）
git diff origin/<既定ブランチ>...HEAD | claude -p "この差分のバグだけを再現条件つきで報告して。修正はしない。" \
  --model <モデル> --effort high --tools "Read,Grep,Glob"

# Codex でレビュー
codex exec -m gpt-6.2-sol -c model_reasoning_effort='"medium"' -s read-only -C <worktree> \
  "origin/<既定ブランチ> との差分のバグだけを再現条件つきで報告して。" </dev/null
```

指摘はコードで確かめ、正しいものを元の worker に直させる。1回失敗したら Effort か担当を上げ、2回失敗したら診断して、その Issue を止めて報告する。

## 5. 報告

Issue ごとに、状態、担当、PR、実行した確認、未解決の点を伝える。worktree とセッションは残し、片付けは頼まれてから `$GD worktree remove <フォルダー>` で行う（`git worktree remove` は使わない）。

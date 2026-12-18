# dotagents

私が普段使っているエージェント用スキルをまとめたリポジトリです。

- Codex
- Claude Code
- Antigravity
- Qwen Code

## 初回セットアップ

```sh
git clone https://github.com/yu1sh/dotagents.git
cd dotagents
python3 install.py --dry-run --adopt
```

`conflict` が出たら、表示された既存スキルとリポジトリ内の同名スキルを見比べてください。内容が異なる既存スキルはそのまま残ります。

変更内容を確認したら導入します。

```sh
python3 install.py --adopt
```

`--adopt` は、内容が一致する既存スキルを `~/.dotagents-backups/` に退避し、リポジトリへのリンクに置き換えます。

## 別の端末で変更を取り込む

```sh
git pull --ff-only
python3 install.py
```

## スキルを追加・編集する

- `skills/` → Codex・Antigravity・Qwen Code
- `claude/skills/` → Claude Code
- `antigravity/skills/` → Antigravity 専用版

対象のフォルダ内でスキルを追加・編集し、コミットしてプッシュします。`skills/` のスキルを Claude Code でも使う場合は、`claude/skills/` にそのスキルへのリンクを置きます。

## 個人ルールも同期する

Codex 用のルールは `instructions/codex/AGENTS.md`、Claude Code と Antigravity の共用ルールは `instructions/shared/AGENTS.md` にあります。

```sh
python3 install.py --dry-run --adopt --instructions
```

変更内容を確認したら導入します。

```sh
python3 install.py --adopt --instructions
```

- Codex は `~/.codex/AGENTS.md` から Codex 用のルールを読みます。
- Claude Code の `~/.claude/CLAUDE.md` と Antigravity の `~/.gemini/config/AGENTS.md` は、共用ルールを指す `~/.agents/AGENTS.md` にリンクします。

`conflict` が表示されたファイルは、その端末の内容とリポジトリ側を見比べてください。内容が一致するファイルは `--adopt` でバックアップしてリンクに切り替えられます。リンクを作ったあとは、別の端末で `git pull --ff-only` するとルールの変更が反映されます。

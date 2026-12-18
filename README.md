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

# dotagents

`debian-server`、`um4rchy`、`yu1sh-asrock-b650pro` でユーザースキルを同期するリポジトリです。

## 各端末での導入

```sh
git clone git@github.com:yu1sh/dotagents.git
cd dotagents
python3 install.py --dry-run --adopt
python3 install.py --adopt
```

GitHub CLI で認証する端末では、次のコマンドでもクローンできます。

```sh
gh repo clone yu1sh/dotagents
```

- `skills/` は Codex と Antigravity の共有スキルです。`~/.agents/skills/` にリンクします。
- `claude/skills/` は Claude Code で使うスキルです。`~/.claude/skills/` にリンクします。共有版を使うスキルはリポジトリ内で `skills/` を参照します。
- `antigravity/skills/` は Antigravity 向けの個別版です。`~/.gemini/config/skills/` にリンクします。

`--adopt` は、中身が一致する既存スキルを `~/.dotagents-backups/` に退避してリンクに置き換えます。`conflict` と表示された項目はそのまま残るので、リポジトリ側と端末側の差分を確認してください。

## 更新

リポジトリ内のファイルを編集してコミット・プッシュし、ほかの端末で `git pull --ff-only` します。新しいスキルを追加したら、各端末で `python3 install.py` を再実行してください。エージェントの新しいセッションで読み込めます。

端末にしかないスキルは、その端末のスキルフォルダから対応するリポジトリ内のフォルダに取り込みます。同名のスキルは差分を確認してから統合します。

## 配布元

- [verify-refs](https://github.com/Aperivue/verify-refs/tree/b938d441cb58711071a3427dc54c0d9c2d3654fb)（[MIT ライセンス](notices/verify-refs-LICENSE)）。実行例を複数のエージェントで使えるように調整しています。
- [101-percent-of-astra-6.3](https://github.com/51bodila/101-percent-of-astra-6.3/tree/e5148a1)（[MIT ライセンス](notices/astra-LICENSE)）。

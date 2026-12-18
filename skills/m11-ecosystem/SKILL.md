---
name: m11-ecosystem
description: "crate の統合やエコシステムに関する質問に使う。Keywords: E0425, E0433, E0603, crate, cargo, dependency, feature flag, workspace, which crate to use, using external C libraries, creating Python extensions, PyO3, wasm, WebAssembly, bindgen, cbindgen, napi-rs, cannot find, private, crate recommendation, best crate for, Cargo.toml, features, crate の推奨, 依存関係の管理, フィーチャーフラグ, ワークスペース, Python バインディング"
user-invocable: false
---

## 現在の依存関係（自動挿入）

!`grep -A 100 '^\[dependencies\]' Cargo.toml 2>/dev/null | head -30 || echo "No Cargo.toml found"`

---

# エコシステムの統合

> **レイヤー 2: 設計上の選択**

## 中核となる問い

**この仕事に適した crate は何か。どう統合すべきか。**

依存関係を追加する前に:
- 標準的な解決策はあるか。
- メンテナンスの状況はどうか。
- API は安定しているか。

---

## 統合に関する判断 → 実装

| 必要なこと | 選択 | crate |
|------|--------|--------|
| シリアライズ | derive ベース | serde, serde_json |
| 非同期ランタイム | tokio か async-std | tokio（最も普及している） |
| HTTP クライアント | 使いやすい | reqwest |
| HTTP サーバー | モダン | axum, actix-web |
| データベース | SQL か ORM | sqlx, diesel |
| CLI の引数解析 | derive ベース | clap |
| エラー処理 | アプリ向けかライブラリ向けか | anyhow, thiserror |
| ロギング | ファサード | tracing, log |

---

## 考え方のプロンプト

依存関係を追加する前に:

1. **きちんとメンテナンスされているか。**
   - 最近のコミットはあるか。
   - issue に活発に対応しているか。
   - 破壊的変更の頻度はどうか。

2. **スコープはどこまでか。**
   - crate 全体が必要か、一部の機能だけで足りるか。
   - フィーチャーフラグで肥大化を抑えられるか。

3. **どう統合されるか。**
   - トレイトベースか、具象型か。
   - 同期か非同期か。
   - どんな境界（bound）を要求するか。

---

## 上流へたどる ↑

ドメインの制約（レイヤー 3）へ:

```
"どの HTTP フレームワークを使うべきか。"
    ↑ 問う: 性能要件は何か。
    ↑ 確認: domain-web（レイテンシ、スループットの必要量）
    ↑ 確認: チームの習熟度（フレームワークへの慣れ）
```

| 問い | たどる先 | 問うこと |
|----------|----------|-----|
| フレームワークの選択 | domain-* | どの制約が重要か。 |
| ライブラリを使うか自作するか | domain-* | デプロイのモデルは何か。 |
| API 設計 | domain-* | 利用者は誰か。 |

---

## 下流へたどる ↓

実装（レイヤー 1）へ:

```
"外部 crate を統合する"
    ↓ m04-zero-cost: トレイト境界とジェネリクス
    ↓ m06-error-handling: エラー型の互換性

"FFI との統合"
    ↓ unsafe-checker: 安全性の要件
    ↓ m12-lifecycle: リソースのクリーンアップ
```

---

## クイックリファレンス

### 言語間の相互運用

| 統合 | crate/ツール | ユースケース |
|-------------|------------|----------|
| C/C++ → Rust | `bindgen` | バインディングの自動生成 |
| Rust → C | `cbindgen` | C ヘッダーのエクスポート |
| Python ↔ Rust | `pyo3` | Python 拡張 |
| Node.js ↔ Rust | `napi-rs` | Node アドオン |
| WebAssembly | `wasm-bindgen` | ブラウザ/WASI |

### Cargo のフィーチャー

| フィーチャー | 目的 |
|---------|---------|
| `[features]` | オプション機能 |
| `default = [...]` | デフォルトのフィーチャー |
| `feature = "serde"` | 条件付きの依存関係 |
| `[workspace]` | 複数 crate のプロジェクト |

## エラーコード早見表

| エラー | 原因 | 修正 |
|-------|-------|-----|
| E0433 | crate が見つからない | Cargo.toml に追加する |
| E0603 | プライベートな項目 | crate のドキュメントを確認する |
| Feature not enabled | オプションのフィーチャー | `features` で有効にする |
| Version conflict | 互換性のない依存関係 | `cargo update` またはバージョンを固定する |
| Duplicate types | crate のバージョンが異なる | ワークスペースで統一する |

---

## crate の選定基準

| 基準 | 良い兆候 | 警戒すべき兆候 |
|-----------|-----------|--------------|
| メンテナンス | 最近のコミットがある | 何年も更新がない |
| コミュニティ | issue/PR が活発 | 反応がない |
| ドキュメント | 例と API ドキュメントがある | ドキュメントが乏しい |
| 安定性 | セマンティックバージョニング | 破壊的変更が頻繁 |
| 依存関係 | 少なく、よく知られている | 多く、無名 |

---

## アンチパターン

| アンチパターン | なぜ悪いか | より良い方法 |
|--------------|---------|--------|
| `extern crate` | 時代遅れ（2018 以降） | `use` だけでよい |
| `#[macro_use]` | グローバルを汚染する | 明示的にインポートする |
| ワイルドカード依存 `*` | 挙動が予測できない | 具体的なバージョンを指定する |
| 依存関係が多すぎる | サプライチェーンのリスク | 本当に必要か評価する |
| 何でもベンダリングする | メンテナンスの負担 | crates.io を信頼する |

---

## 関連スキル

| 状況 | 参照先 |
|------|-----|
| エラー型の設計 | m06-error-handling |
| トレイトの統合 | m04-zero-cost |
| FFI の安全性 | unsafe-checker |
| リソース管理 | m12-lifecycle |

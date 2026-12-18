---
name: m12-lifecycle
description: "リソースのライフサイクルを設計するときに使う。Keywords: RAII, Drop, resource lifecycle, connection pool, lazy initialization, connection pool design, resource cleanup patterns, cleanup, scope, OnceCell, Lazy, once_cell, OnceLock, transaction, session management, when is Drop called, cleanup on error, guard pattern, scope guard, リソースのライフサイクル, コネクションプール, 遅延初期化, リソースのクリーンアップ, RAII パターン"
user-invocable: false
---

# リソースのライフサイクル

> **レイヤー 2: 設計上の選択**

## 中核となる問い

**このリソースはいつ作成し、使用し、クリーンアップすべきか。**

ライフサイクルを実装する前に:
- リソースのスコープは何か。
- クリーンアップの責任は誰が持つか。
- エラー時にどうなるか。

---

## ライフサイクルのパターン → 実装

| パターン | いつ使うか | 実装 |
|---------|------|----------------|
| RAII | 自動でクリーンアップしたいとき | `Drop` トレイト |
| 遅延初期化 | 作成を遅らせたいとき | `OnceLock`, `LazyLock` |
| プール | 高価なリソースを再利用したいとき | `r2d2`, `deadpool` |
| ガード | スコープ内でのアクセス | `MutexGuard` パターン |
| スコープ | トランザクションの境界 | 独自の struct + Drop |

---

## 考え方のプロンプト

ライフサイクルを設計する前に:

1. **リソースのコストはどの程度か。**
   - 安価 → 使うたびに作成する
   - 高価 → プールまたはキャッシュする
   - グローバル → 遅延初期化のシングルトン

2. **スコープは何か。**
   - 関数内に閉じる → スタック割り当て
   - リクエスト単位 → 引数で渡す、または抽出する
   - アプリケーション全体 → static または Arc

3. **エラー時はどうするか。**
   - クリーンアップが必須 → Drop
   - クリーンアップは任意 → 明示的な close
   - クリーンアップが失敗しうる → close から Result を返す

---

## 上流へたどる ↑

ドメインの制約（レイヤー 3）へ:

```
"データベース接続をどう管理すべきか。"
    ↑ 問う: 接続のコストはどれくらいか。
    ↑ 確認: domain-*（レイテンシの要件）
    ↑ 確認: インフラ（接続数の上限）
```

| 問い | たどる先 | 問うこと |
|----------|----------|-----|
| コネクションプール | domain-* | 許容できるレイテンシはどれくらいか。 |
| リソースの上限 | domain-* | インフラの制約は何か。 |
| トランザクションのスコープ | domain-* | 何をアトミックにする必要があるか。 |

---

## 下流へたどる ↓

実装（レイヤー 1）へ:

```
"自動クリーンアップが必要"
    ↓ m02-resource: Drop を実装する
    ↓ m01-ownership: クリーンアップを担う所有者を明確にする

"遅延初期化が必要"
    ↓ m03-mutability: スレッド安全には OnceLock
    ↓ m07-concurrency: 同期には LazyLock

"コネクションプールが必要"
    ↓ m07-concurrency: スレッド安全なプール
    ↓ m02-resource: 共有には Arc
```

---

## クイックリファレンス

| パターン | 型 | ユースケース |
|---------|------|----------|
| RAII | `Drop` トレイト | スコープを抜けたときの自動クリーンアップ |
| 遅延初期化 | `OnceLock`, `LazyLock` | 初期化の遅延 |
| プール | `r2d2`, `deadpool` | 接続の再利用 |
| ガード | `MutexGuard` | スコープ内でのロック解放 |
| スコープ | 独自の struct | トランザクションの境界 |

## ライフサイクルのイベント

| イベント | Rust の仕組み |
|-------|----------------|
| 作成 | `new()`, `Default` |
| 遅延初期化 | `OnceLock::get_or_init` |
| 使用 | `&self`, `&mut self` |
| クリーンアップ | `Drop::drop()` |

## パターンのテンプレート

### RAII ガード

```rust
struct FileGuard {
    path: PathBuf,
    _handle: File,
}

impl Drop for FileGuard {
    fn drop(&mut self) {
        // クリーンアップ: 一時ファイルを削除する
        let _ = std::fs::remove_file(&self.path);
    }
}
```

### 遅延初期化のシングルトン

```rust
use std::sync::OnceLock;

static CONFIG: OnceLock<Config> = OnceLock::new();

fn get_config() -> &'static Config {
    CONFIG.get_or_init(|| {
        Config::load().expect("config required")
    })
}
```

---

## よくあるエラー

| エラー | 原因 | 修正 |
|-------|-------|-----|
| リソースリーク | Drop を忘れた | Drop か RAII ラッパーを実装する |
| 二重解放 | 手動のメモリ管理 | Rust に任せる |
| ドロップ後の使用 | ダングリング参照 | ライフタイムを確認する |
| E0509 Drop からのムーブ | 所有するフィールドをムーブしている | `Option::take()` |
| プールの枯渇 | 返却されていない | Drop で確実に返却する |

---

## アンチパターン

| アンチパターン | なぜ悪いか | より良い方法 |
|--------------|---------|--------|
| 手動のクリーンアップ | 忘れやすい | RAII/Drop |
| `lazy_static!` | 外部依存になる | `std::sync::OnceLock` |
| グローバルな可変状態 | スレッド安全でない | `OnceLock` か適切な同期 |
| close を忘れる | リソースリーク | Drop を実装する |

---

## 関連スキル

| 状況 | 参照先 |
|------|-----|
| スマートポインタ | [m02-resource](../rust-review/references/basics/m02-resource/guide.md) |
| スレッド安全な初期化 | m07-concurrency |
| ドメインのスコープ | m09-domain |
| クリーンアップ中のエラー | m06-error-handling |

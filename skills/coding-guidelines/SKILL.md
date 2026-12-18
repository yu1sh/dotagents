---
name: coding-guidelines
description: "Rust のコードスタイルやベストプラクティスについて尋ねるときに使う。キーワード: naming, formatting, comment, clippy, rustfmt, lint, code style, best practice, P.NAM, G.FMT, code review, naming convention, variable naming, function naming, type naming, 命名規則, コードスタイル, フォーマット, ベストプラクティス, コードレビュー, 命名の付け方"
source: https://rust-coding-guidelines.github.io/rust-coding-guidelines-zh/
user-invocable: false
---

# Rust コーディングガイドライン（コア 50 規則）

## 命名（Rust 固有）

| 規則 | ガイドライン |
|------|-----------|
| `get_` プレフィックスを付けない | `fn get_name()` ではなく `fn name()` |
| イテレータの規約 | `iter()` / `iter_mut()` / `into_iter()` |
| 変換の命名 | `as_`（低コストな参照）、`to_`（高コスト）、`into_`（所有権の消費） |
| static 変数のプレフィックス | `static` には `G_CONFIG`、`const` にはプレフィックスなし |

## データ型

| 規則 | ガイドライン |
|------|-----------|
| newtype を使う | ドメインの意味づけに `struct Email(String)` |
| スライスパターンを優先する | `if let [first, .., last] = slice` |
| 事前に確保する | `Vec::with_capacity()`、`String::with_capacity()` |
| Vec の乱用を避ける | 固定サイズには配列を使う |

## 文字列

| 規則 | ガイドライン |
|------|-----------|
| バイトを優先する | ASCII なら `s.chars()` より `s.bytes()` |
| `Cow<str>` を使う | 借用したデータを変更する可能性があるとき |
| `format!` を使う | `+` による文字列連結より優先する |
| 入れ子の反復を避ける | 文字列に対する `contains()` は O(n*m) |

## エラー処理

| 規則 | ガイドライン |
|------|-----------|
| `?` による伝播を使う | `try!()` マクロではなく |
| `unwrap()` より `expect()` | 値が保証されているとき |
| 不変条件にはアサーション | 関数の冒頭で `assert!` |

## メモリ

| 規則 | ガイドライン |
|------|-----------|
| 意味のあるライフタイム名 | `'a` だけでなく `'src`、`'ctx` |
| RefCell には `try_borrow()` | パニックを避ける |
| 変換にはシャドーイング | `let x = x.parse()?` |

## 並行性

| 規則 | ガイドライン |
|------|-----------|
| ロックの順序を明確にする | デッドロックを防ぐ |
| プリミティブにはアトミック | bool/usize に Mutex は使わない |
| メモリオーダーを慎重に選ぶ | Relaxed/Acquire/Release/SeqCst |

## 非同期

| 規則 | ガイドライン |
|------|-----------|
| CPU バウンドは同期で | 非同期は I/O のためのもの |
| await をまたいでロックを保持しない | スコープ付きのガードを使う |

## マクロ

| 規則 | ガイドライン |
|------|-----------|
| 必要な場合以外は避ける | 関数やジェネリクスを優先する |
| Rust の構文に従う | マクロの入力は Rust のように見えるようにする |

## 非推奨 → より良い代替

| 非推奨 | より良い代替 | バージョン |
|------------|--------|-------|
| `lazy_static!` | `std::sync::OnceLock` | 1.70 |
| `once_cell::Lazy` | `std::sync::LazyLock` | 1.80 |
| `std::sync::mpsc` | `crossbeam::channel` | - |
| `std::sync::Mutex` | `parking_lot::Mutex` | - |
| `failure`/`error-chain` | `thiserror`/`anyhow` | - |
| `try!()` | `?` operator | 2018 |

## クイックリファレンス

```
命名: snake_case（関数/変数）、CamelCase（型）、SCREAMING_CASE（定数）
フォーマット: rustfmt（そのまま使う）
ドキュメント: 公開項目には ///、モジュールには //!
Lint: #![warn(clippy::all)]
```

Claude は Rust の規約をよく知っている。ここに挙げたのは、自明でない Rust 固有の規則である。

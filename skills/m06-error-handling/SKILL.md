---
name: m06-error-handling
description: "重要: エラー処理に使う。トリガー: Result, Option, Error, ?, unwrap, expect, panic, anyhow, thiserror, when to panic vs return Result, custom error, error propagation, エラー処理, Result の使い方, いつ panic を使うか"
user-invocable: false
---

# エラー処理

> **レイヤー 1: 言語の仕組み**

## 核心の問い

**この失敗は想定内か、それともバグか。**

エラー処理の方針を選ぶ前に:
- 通常の動作でも失敗しうるか
- この失敗を誰が処理すべきか
- 呼び出し側にはどんなコンテキストが必要か

---

## エラー → 設計上の問い

| パターン | こう言うだけでは不十分 | 代わりにこう問う |
|---------|----------------|-------------|
| unwrap がパニックする | 「? を使う」 | ここで None/Err は実際にありうるのか |
| ? で型が合わない | 「anyhow を使う」 | エラー型は正しく設計されているか |
| エラーのコンテキストが失われる | 「.context() を追加する」 | 呼び出し側は何を知る必要があるか |
| エラーのバリアントが多すぎる | 「Box<dyn Error> を使う」 | エラーの粒度は適切か |

---

## 思考プロンプト

エラーを処理する前に:

1. **どの種類の失敗か**
   - 想定内 → Result<T, E>
   - 不在が正常 → Option<T>
   - バグ/不変条件 → panic!
   - 回復不能 → panic!

2. **誰が処理するか**
   - 呼び出し側 → ? で伝播する
   - 現在の関数 → match/if-let
   - ユーザー → わかりやすいエラーメッセージ
   - プログラマ → メッセージ付きの panic

3. **どんなコンテキストが必要か**
   - エラーの種類 → thiserror のバリアント
   - 呼び出しの連鎖 → anyhow::Context
   - デバッグ情報 → anyhow または tracing

---

## 上位へたどる ↑

エラー戦略が定まらないとき:

```
"Should I return Result or Option?"
    ↑ Ask: Is absence/failure normal or exceptional?
    ↑ Check: m09-domain (what does domain say?)
    ↑ Check: domain-* (error handling requirements)
```

| 状況 | たどる先 | 問い |
|-----------|----------|----------|
| unwrap が多すぎる | m09-domain | データモデルは適切か |
| エラーのコンテキスト設計 | m13-domain-error | どんな回復が必要か |
| ライブラリとアプリのエラー | m11-ecosystem | 利用者は誰か |

---

## 下位へたどる ↓

設計から実装へ。

```
"Expected failure, library code"
    ↓ Use: thiserror for typed errors

"Expected failure, application code"
    ↓ Use: anyhow for ergonomic errors

"Absence is normal (find, get, lookup)"
    ↓ Use: Option<T>

"Bug or invariant violation"
    ↓ Use: panic!, assert!, unreachable!

"Need to propagate with context"
    ↓ Use: .context("what was happening")
```

---

## クイックリファレンス

| パターン | 使う場面 | 例 |
|---------|------|---------|
| `Result<T, E>` | 回復可能なエラー | `fn read() -> Result<String, io::Error>` |
| `Option<T>` | 不在が正常 | `fn find() -> Option<&Item>` |
| `?` | エラーを伝播する | `let data = file.read()?;` |
| `unwrap()` | 開発/テストのみ | `config.get("key").unwrap()` |
| `expect()` | 不変条件が成り立つ | `env.get("HOME").expect("HOME set")` |
| `panic!` | 回復不能 | `panic!("critical failure")` |

## ライブラリとアプリケーション

| 文脈 | エラー用 crate | 理由 |
|---------|-------------|-----|
| ライブラリ | `thiserror` | 利用者に型付きエラーを提供する |
| アプリケーション | `anyhow` | エラー処理が扱いやすい |
| 混在 | 両方 | 境界では thiserror、内部では anyhow |

## 判断フローチャート

```
Is failure expected?
├─ Yes → Is absence the only "failure"?
│        ├─ Yes → Option<T>
│        └─ No → Result<T, E>
│                 ├─ Library → thiserror
│                 └─ Application → anyhow
└─ No → Is it a bug?
        ├─ Yes → panic!, assert!
        └─ No → Consider if really unrecoverable

Use ? → Need context?
├─ Yes → .context("message")
└─ No → Plain ?
```

---

## よくあるエラー

| エラー | 原因 | 修正 |
|-------|-------|-----|
| `unwrap()` のパニック | 未処理の None/Err | `?` か match を使う |
| 型の不一致 | エラー型が異なる | `anyhow` か `From` を使う |
| コンテキストの喪失 | コンテキストなしの `?` | `.context()` を追加する |
| `cannot use ?` | Result を返していない | `Result<(), E>` を返す |

---

## アンチパターン

| アンチパターン | なぜ悪いか | より良い方法 |
|--------------|---------|--------|
| どこでも `.unwrap()` | 本番でパニックする | `.expect("reason")` か `?` |
| エラーを黙って無視する | バグが隠れる | 処理するか伝播する |
| 想定内のエラーに `panic!` | UX が悪く、回復できない | Result |
| どこでも Box<dyn Error> | 型情報が失われる | thiserror |

---

## 関連スキル

| 場面 | 参照 |
|------|-----|
| ドメインのエラー戦略 | m13-domain-error |
| crate の境界 | m11-ecosystem |
| 型安全なエラー | m05-type-driven |
| メンタルモデル | [m14-mental-model](../rust-review/references/basics/m14-mental-model/guide.md) |

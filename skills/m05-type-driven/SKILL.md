---
name: m05-type-driven
description: "重要: 型駆動設計に使う。トリガー: type state, PhantomData, newtype, marker trait, builder pattern, make invalid states unrepresentable, compile-time validation, sealed trait, ZST, 型状態, newtype パターン, 型駆動設計"
user-invocable: false
---

# 型駆動設計

> **レイヤー 1: 言語の仕組み**

## 核心の問い

**型システムで不正な状態をどう防げるか。**

実行時チェックに頼る前に:
- コンパイラでこのエラーを検出できないか
- 不正な状態を表現不可能にできないか
- 型で不変条件を符号化できないか

---

## エラー → 設計上の問い

| パターン | こう言うだけでは不十分 | 代わりにこう問う |
|---------|----------------|-------------|
| プリミティブ型への執着 | 「ただの文字列だ」 | この値は何を表しているのか |
| 真偽値フラグ | 「is_valid フラグを追加する」 | 状態を型にできないか |
| あらゆる場所の Option | 「None を確認する」 | 不在は本当にありうるのか |
| 実行時の検証 | 「不正なら Err を返す」 | 構築時に検証できないか |

---

## 思考プロンプト

実行時の検証を加える前に:

1. **型で制約を符号化できるか**
   - 数値の範囲 → 境界付きの型または newtype
   - 有効な状態 → 型状態（typestate）パターン
   - 意味の区別 → newtype

2. **検証はいつ可能か**
   - 構築時 → 検証済みの newtype
   - 状態遷移時 → 型状態
   - 実行時のみ → 明確なエラーを持つ Result

3. **不変条件を知る必要があるのは誰か**
   - コンパイラ → 型レベルの符号化
   - API の利用者 → 明確な型シグネチャ
   - 実行時のみ → ドキュメント

---

## 上位へたどる ↑

型の設計が定まらないとき:

```
"Need to validate email format"
    ↑ Ask: Is this a domain value object?
    ↑ Check: m09-domain (Email as Value Object)
    ↑ Check: domain-* (validation requirements)
```

| 状況 | たどる先 | 問い |
|-----------|----------|----------|
| どの型を作るか | m09-domain | ドメインモデルは何か |
| 状態機械の設計 | m09-domain | 有効な遷移は何か |
| マーカートレイトの利用 | m04-zero-cost | 静的ディスパッチか動的ディスパッチか |

---

## 下位へたどる ↓

設計から実装へ。

```
"Need type-safe wrapper for primitives"
    ↓ Newtype: struct UserId(u64);

"Need compile-time state validation"
    ↓ Type State: Connection<Connected>

"Need to track phantom type parameters"
    ↓ PhantomData: PhantomData<T>

"Need capability markers"
    ↓ Marker Trait: trait Validated {}

"Need gradual construction"
    ↓ Builder: Builder::new().field(x).build()
```

---

## クイックリファレンス

| パターン | 目的 | 例 |
|---------|---------|---------|
| Newtype | 型安全性 | `struct UserId(u64);` |
| 型状態 | 状態機械 | `Connection<Connected>` |
| PhantomData | 変性/ライフタイム | `PhantomData<&'a T>` |
| マーカートレイト | 能力フラグ | `trait Validated {}` |
| Builder | 段階的な構築 | `Builder::new().name("x").build()` |
| Sealed トレイト | 外部からの実装を防ぐ | `mod private { pub trait Sealed {} }` |

## パターンの例

### Newtype

```rust
struct Email(String);  // 任意の文字列ではない

impl Email {
    pub fn new(s: &str) -> Result<Self, ValidationError> {
        // 一度だけ検証し、以後は信頼する
        validate_email(s)?;
        Ok(Self(s.to_string()))
    }
}
```

### 型状態

```rust
struct Connection<State>(TcpStream, PhantomData<State>);

struct Disconnected;
struct Connected;
struct Authenticated;

impl Connection<Disconnected> {
    fn connect(self) -> Connection<Connected> { ... }
}

impl Connection<Connected> {
    fn authenticate(self) -> Connection<Authenticated> { ... }
}
```

---

## 判断ガイド

| 必要なこと | パターン |
|------|---------|
| プリミティブ型の型安全性 | Newtype |
| コンパイル時の状態検証 | 型状態 |
| ライフタイム/変性のマーカー | PhantomData |
| 能力フラグ | マーカートレイト |
| 段階的な構築 | Builder |
| 実装の集合を閉じる | Sealed トレイト |
| サイズゼロの型マーカー | ZST の struct |

---

## アンチパターン

| アンチパターン | なぜ悪いか | より良い方法 |
|--------------|---------|--------|
| 状態を真偽値フラグで表す | 実行時エラー | 型状態 |
| 意味のある型を String で表す | 型安全性がない | Newtype |
| 未初期化を Option で表す | 不変条件が不明確 | Builder |
| 不変条件のあるフィールドを公開する | 不変条件の違反 | 非公開 + 検証付きの new() |

---

## 関連スキル

| 場面 | 参照 |
|------|-----|
| ドメインモデリング | m09-domain |
| トレイト設計 | m04-zero-cost |
| コンストラクタでのエラー処理 | m06-error-handling |
| アンチパターン | [m15-anti-pattern](../rust-review/references/basics/m15-anti-pattern/guide.md) |

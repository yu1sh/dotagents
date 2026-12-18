---
name: m04-zero-cost
description: "重要: ジェネリクス、トレイト、ゼロコスト抽象化に使う。トリガー: E0277, E0308, E0599, generic, trait, impl, dyn, where, monomorphization, static dispatch, dynamic dispatch, impl Trait, trait bound not satisfied, ジェネリクス, トレイト, ゼロコスト抽象化, 単相化"
user-invocable: false
---

# ゼロコスト抽象化

> **レイヤー 1: 言語の仕組み**

## 核心の問い

**コンパイル時の多態性と実行時の多態性のどちらが必要か。**

ジェネリクスとトレイトオブジェクトのどちらかを選ぶ前に:
- 型はコンパイル時にわかっているか
- 異種のコレクションが必要か
- 性能面での優先事項は何か

---

## エラー → 設計上の問い

| エラー | こう言うだけでは不十分 | 代わりにこう問う |
|-------|----------------|-------------|
| E0277 | 「トレイト境界を追加する」 | この抽象化は適切な水準にあるか |
| E0308 | 「型を直す」 | 型は統一すべきか、区別すべきか |
| E0599 | 「トレイトをインポートする」 | そのトレイトは適切な抽象化か |
| E0038 | 「オブジェクト安全にする」 | 本当に動的ディスパッチが必要か |

---

## 思考プロンプト

トレイト境界を追加する前に:

1. **どの抽象化が必要か**
   - 同じ振る舞い、異なる型 → トレイト
   - 異なる振る舞い、同じ型 → enum
   - 抽象化は不要 → 具象型

2. **型はいつ決まるか**
   - コンパイル時 → ジェネリクス（静的ディスパッチ）
   - 実行時 → トレイトオブジェクト（動的ディスパッチ）

3. **トレードオフで何を優先するか**
   - 性能 → ジェネリクス
   - コンパイル時間 → トレイトオブジェクト
   - 柔軟性 → ケースによる

---

## 上位へたどる ↑

型システムに阻まれるとき:

```
E0277 (trait bound not satisfied)
    ↑ Ask: Is the abstraction level correct?
    ↑ Check: m09-domain (what behavior is being abstracted?)
    ↑ Check: m05-type-driven (should use newtype?)
```

| 解消しないエラー | たどる先 | 問い |
|-----------------|----------|----------|
| 複雑なトレイト境界 | m09-domain | 抽象化は適切か |
| オブジェクト安全性の問題 | m05-type-driven | 型状態（typestate）で解決できないか |
| 型の爆発 | m10-performance | dyn のオーバーヘッドを受け入れるか |

---

## 下位へたどる ↓

設計から実装へ。

```
"Need to abstract over types with same behavior"
    ↓ Types known at compile time → impl Trait or generics
    ↓ Types determined at runtime → dyn Trait

"Need collection of different types"
    ↓ Closed set → enum
    ↓ Open set → Vec<Box<dyn Trait>>

"Need to return different types"
    ↓ Same type → impl Trait
    ↓ Different types → Box<dyn Trait>
```

---

## クイックリファレンス

| パターン | ディスパッチ | コードサイズ | 実行時コスト |
|---------|----------|-----------|--------------|
| `fn foo<T: Trait>()` | 静的 | 肥大する | ゼロ |
| `fn foo(x: &dyn Trait)` | 動的 | 最小 | vtable 参照 |
| `impl Trait` の戻り値 | 静的 | 肥大する | ゼロ |
| `Box<dyn Trait>` | 動的 | 最小 | 確保 + vtable |

## 構文の比較

```rust
// 静的ディスパッチ - 型はコンパイル時に決まる
fn process(x: impl Display) { }      // 引数の位置
fn process<T: Display>(x: T) { }     // 明示的なジェネリクス
fn get() -> impl Display { }         // 戻り値の位置

// 動的ディスパッチ - 型は実行時に決まる
fn process(x: &dyn Display) { }      // 参照
fn process(x: Box<dyn Display>) { }  // 所有
```

## エラーコード一覧

| エラー | 原因 | 手早い修正 |
|-------|-------|-----------|
| E0277 | 型がトレイトを実装していない | impl を追加するか、境界を変える |
| E0308 | 型の不一致 | ジェネリクスのパラメータを確認する |
| E0599 | メソッドが見つからない | `use` でトレイトをインポートする |
| E0038 | トレイトがオブジェクト安全でない | ジェネリクスを使うか、設計を見直す |

---

## 判断ガイド

| シナリオ | 選ぶもの | 理由 |
|----------|--------|-----|
| 性能が重要 | ジェネリクス | 実行時コストがゼロ |
| 異種のコレクション | `dyn Trait` | 実行時に異なる型を扱える |
| プラグインアーキテクチャ | `dyn Trait` | コンパイル時には型が未知 |
| コンパイル時間を減らす | `dyn Trait` | 単相化が少なくなる |
| 小さく既知の型の集合 | `enum` | 間接参照がない |

---

## オブジェクト安全性

トレイトがオブジェクト安全であるための条件:
- `Self: Sized` 境界を持たない
- `Self` を返さない
- ジェネリックなメソッドを持たない
- オブジェクト安全でないメソッドには `where Self: Sized` を使う

---

## アンチパターン

| アンチパターン | なぜ悪いか | より良い方法 |
|--------------|---------|--------|
| すべてを過度にジェネリックにする | コンパイル時間、複雑さ | 可能なら具象型を使う |
| 既知の型に `dyn` | 不要な間接参照 | ジェネリクス |
| 複雑なトレイト階層 | 理解しにくい | よりシンプルな設計 |
| オブジェクト安全性を無視する | 柔軟性が制限される | 必要なら dyn を見越して設計する |

---

## 関連スキル

| 場面 | 参照 |
|------|-----|
| 型駆動設計 | m05-type-driven |
| ドメインの抽象化 | m09-domain |
| 性能への懸念 | m10-performance |
| Send/Sync 境界 | m07-concurrency |

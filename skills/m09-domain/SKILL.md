---
name: m09-domain
description: "重要: ドメインモデリングに使う。Triggers: domain model, DDD, domain-driven design, entity, value object, aggregate, repository pattern, business rules, validation, invariant, ドメインモデル, ドメイン駆動設計, ビジネスルール"
user-invocable: false
---

# ドメインモデリング

> **レイヤー 2: 設計上の選択**

## 中核となる問い

**この概念はドメインの中でどんな役割を持つか。**

コードでモデリングする前に、次を把握する。
- エンティティ（同一性が重要）か、値オブジェクト（交換可能）か。
- どの不変条件を維持しなければならないか。
- 集約の境界はどこか。

---

## ドメイン概念 → Rust のパターン

| ドメイン概念 | Rust のパターン | 所有権（ownership）への含意 |
|----------------|--------------|----------------------|
| エンティティ | struct + Id | 所有され、一意の同一性を持つ |
| 値オブジェクト | struct + Clone/Copy | 共有可能、不変 |
| 集約ルート | 子を所有する struct | 所有権のツリーが明確 |
| リポジトリ | トレイト（trait） | 永続化を抽象化する |
| ドメインイベント | enum | 状態の変化を表す |
| サービス | impl ブロック / 自由関数 | 状態を持たない操作 |

---

## 考え方のプロンプト

ドメインの型を作る前に:

1. **この概念の同一性は何か。**
   - 一意の同一性が必要 → エンティティ（Id フィールド）
   - 値によって交換可能 → 値オブジェクト（Clone/Copy）

2. **どの不変条件が成り立たなければならないか。**
   - 常に有効 → プライベートフィールド + 検証付きコンストラクタ
   - 遷移ルールがある → 型状態（typestate）パターン

3. **このデータは誰が所有するか。**
   - 単一の所有者（親） → 所有するフィールド
   - 共有参照 → Arc/Rc
   - 弱い参照 → Weak

---

## 上流へたどる ↑

ドメインの制約（レイヤー 3）へ:

```
"Transaction をどうモデリングすべきか。"
    ↑ 問う: トランザクションを律するドメインルールは何か。
    ↑ 確認: domain-fintech（監査、精度の要件）
    ↑ 確認: ビジネス関係者（どんな不変条件があるか）
```

| 設計上の問い | たどる先 | 問うこと |
|-----------------|----------|-----|
| エンティティか値オブジェクトか | domain-* | 2 つのインスタンスを「同じ」とみなす基準は何か。 |
| 集約の境界 | domain-* | 何をまとめて一貫させる必要があるか。 |
| 検証ルール | domain-* | どのビジネスルールが適用されるか。 |

---

## 下流へたどる ↓

実装（レイヤー 1）へ:

```
"エンティティとしてモデリングする"
    ↓ m01-ownership: 所有され、一意
    ↓ m05-type-driven: Id は newtype にする

"値オブジェクトとしてモデリングする"
    ↓ m01-ownership: Clone/Copy で問題ない
    ↓ m05-type-driven: 構築時に検証する

"集約としてモデリングする"
    ↓ m01-ownership: 親が子を所有する
    ↓ m02-resource: 集約内で共有するなら Rc を検討する
```

---

## クイックリファレンス

| DDD の概念 | Rust のパターン | 例 |
|-------------|--------------|---------|
| 値オブジェクト | newtype | `struct Email(String);` |
| エンティティ | 構造体 + ID | `struct User { id: UserId, ... }` |
| 集約 | モジュールの境界 | `mod order { ... }` |
| リポジトリ | トレイト | `trait UserRepo { fn find(...) }` |
| ドメインイベント | enum | `enum OrderEvent { Created, ... }` |

## パターンのテンプレート

### 値オブジェクト

```rust
struct Email(String);

impl Email {
    pub fn new(s: &str) -> Result<Self, ValidationError> {
        validate_email(s)?;
        Ok(Self(s.to_string()))
    }
}
```

### エンティティ

```rust
struct UserId(Uuid);

struct User {
    id: UserId,
    email: Email,
    // ... 他のフィールド
}

impl PartialEq for User {
    fn eq(&self, other: &Self) -> bool {
        self.id == other.id  // 同一性による等価判定
    }
}
```

### 集約

```rust
mod order {
    pub struct Order {
        id: OrderId,
        items: Vec<OrderItem>,  // 所有する子
        // ...
    }

    impl Order {
        pub fn add_item(&mut self, item: OrderItem) {
            // 集約の不変条件を守らせる
        }
    }
}
```

---

## よくある間違い

| 間違い | なぜ問題か | より良い方法 |
|---------|-----------|--------|
| プリミティブ型への執着 | 型安全性がない | newtype でラップする |
| 不変条件を持つ公開フィールド | 不変条件が破られる | プライベートにしてアクセサを用意する |
| 集約の内部の漏洩 | カプセル化が壊れる | ルートのメソッドで操作する |
| 意味を持つ型に String を使う | 検証がない | 検証付き newtype |

---

## 関連スキル

| 状況 | 参照先 |
|------|-----|
| 型駆動の実装 | m05-type-driven |
| 集約の所有権 | [m01-ownership](../rust-review/references/basics/m01-ownership/guide.md) |
| ドメインのエラー処理 | m13-domain-error |
| 特定ドメインのルール | domain-* |

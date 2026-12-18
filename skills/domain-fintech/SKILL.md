---
name: domain-fintech
description: "フィンテックアプリを作るときに使う。キーワード: fintech, trading, decimal, currency, financial, money, transaction, ledger, payment, exchange rate, precision, rounding, accounting, 金融, 取引システム, 通貨, 決済"
user-invocable: false
---

# フィンテックドメイン

> **レイヤー 3: ドメイン制約**

## ドメイン制約 → 設計への含意

| ドメインの規則 | 設計上の制約 | Rust での含意 |
|-------------|-------------------|------------------|
| 監査証跡 | 不変のレコード | Arc<T>、変更しない |
| 精度 | 浮動小数点を使わない | rust_decimal |
| 一貫性 | トランザクション境界 | 所有権を明確にする |
| コンプライアンス | 完全なロギング | 構造化トレーシング |
| 再現性 | 決定的な実行 | 競合状態がない |

---

## 重要な制約

### 金融の精度

```
RULE: お金に f64 を使わない
WHY: 浮動小数点は精度を失う
RUST: rust_decimal::Decimal を使う
```

### 監査要件

```
RULE: すべての取引は不変で追跡可能でなければならない
WHY: 規制への準拠、紛争の解決
RUST: 共有には Arc<T>、イベントソーシングパターン
```

### 一貫性

```
RULE: お金が消えたり現れたりしてはならない
WHY: 複式簿記の原則
RUST: 合計を検証する取引型
```

---

## 下位への追跡 ↓

制約から設計（レイヤー 2）へ:

```
"不変の取引レコードが必要"
    ↓ m09-domain: 値オブジェクトとしてモデル化する
    ↓ m01-ownership: 共有する不変データには Arc を使う

"正確な十進数演算が必要"
    ↓ m05-type-driven: 通貨/金額には newtype
    ↓ rust_decimal: Decimal 型を使う

"トランザクション境界が必要"
    ↓ m12-lifecycle: トランザクションスコープの RAII
    ↓ m09-domain: 集約の境界
```

---

## 主要な crate

| 目的 | crate |
|---------|-------|
| 十進数演算 | rust_decimal |
| 日付/時刻 | chrono, time |
| UUID | uuid |
| シリアライズ | serde |
| バリデーション | validator |

## 設計パターン

| パターン | 目的 | 実装 |
|---------|---------|----------------|
| 通貨の newtype | 型安全性 | `struct Amount(Decimal);` |
| トランザクション | アトミックな操作 | イベントソーシング |
| 監査ログ | 追跡可能性 | トレース ID 付きの構造化ロギング |
| 元帳 | 複式簿記 | 借方/貸方の釣り合い |

## コードパターン: 通貨型

```rust
use rust_decimal::Decimal;

#[derive(Clone, Debug, PartialEq)]
pub struct Amount {
    value: Decimal,
    currency: Currency,
}

impl Amount {
    pub fn new(value: Decimal, currency: Currency) -> Self {
        Self { value, currency }
    }

    pub fn add(&self, other: &Amount) -> Result<Amount, CurrencyMismatch> {
        if self.currency != other.currency {
            return Err(CurrencyMismatch);
        }
        Ok(Amount::new(self.value + other.value, self.currency))
    }
}
```

---

## よくある間違い

| 間違い | ドメイン違反 | 修正 |
|---------|-----------------|-----|
| f64 を使う | 精度の損失 | rust_decimal |
| 可変なトランザクション | 監査証跡が壊れる | 不変 + イベント |
| 金額に String を使う | 検証がない | 検証付きの newtype |
| オーバーフローを黙って許す | お金が消える | checked 演算 |

---

## レイヤー 1 への追跡

| 制約 | レイヤー 2 のパターン | レイヤー 1 の実装 |
|------------|-----------------|------------------------|
| 不変のレコード | イベントソーシング | Arc<T>、Clone |
| トランザクションスコープ | 集約 | 所有された子 |
| 精度 | 値オブジェクト | rust_decimal の newtype |
| スレッド安全な共有 | 共有される不変データ | Arc（Rc ではない） |

---

## 関連スキル

| 状況 | 参照先 |
|------|-----|
| 値オブジェクトの設計 | m09-domain |
| 不変データのための所有権 | [m01-ownership](../rust-review/references/basics/m01-ownership/guide.md) |
| 共有のための Arc | [m02-resource](../rust-review/references/basics/m02-resource/guide.md) |
| エラー処理 | m13-domain-error |

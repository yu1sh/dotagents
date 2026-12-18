---
name: m13-domain-error
description: "ドメインのエラー処理を設計するときに使う。Keywords: domain error, error categorization, recovery strategy, retry, fallback, domain error hierarchy, user-facing vs internal errors, error code design, circuit breaker, graceful degradation, resilience, error context, backoff, retry with backoff, error recovery, transient vs permanent error, ドメインエラー, エラーの分類, リカバリ戦略, リトライ, サーキットブレーカー, グレースフルデグラデーション"
user-invocable: false
---

# ドメインエラーの戦略

> **レイヤー 2: 設計上の選択**

## 中核となる問い

**このエラーを誰が処理する必要があり、どう回復すべきか。**

エラー型を設計する前に:
- ユーザーに見せるものか、内部向けか。
- 回復は可能か。
- デバッグにはどんなコンテキストが必要か。

---

## エラーの分類

| エラーの種類 | 対象者 | 回復 | 例 |
|------------|----------|----------|---------|
| ユーザー向け | エンドユーザー | 次の行動を案内する | `InvalidEmail`, `NotFound` |
| 内部 | 開発者 | デバッグ情報を残す | `DatabaseError`, `ParseError` |
| システム | 運用/SRE | 監視・アラート | `ConnectionTimeout`, `RateLimited` |
| 一時的（transient） | 自動化 | リトライ | `NetworkError`, `ServiceUnavailable` |
| 恒久的（permanent） | 人間 | 調査 | `ConfigInvalid`, `DataCorrupted` |

---

## 考え方のプロンプト

エラー型を設計する前に:

1. **このエラーを誰が見るか。**
   - エンドユーザー → 分かりやすく、次の行動が分かるメッセージ
   - 開発者 → 詳細で、デバッグしやすい
   - 運用 → 構造化されていて、アラートを出せる

2. **回復できるか。**
   - 一時的 → バックオフ付きでリトライ
   - 縮退可能 → フォールバック値
   - 恒久的 → 早く失敗させ、アラートを出す

3. **どんなコンテキストが必要か。**
   - 呼び出しの連鎖 → anyhow::Context
   - リクエスト ID → 構造化ロギング
   - 入力データ → エラーのペイロード

---

## 上流へたどる ↑

ドメインの制約（レイヤー 3）へ:

```
"決済の失敗をどう処理すべきか。"
    ↑ 問う: リトライに関するビジネスルールは何か。
    ↑ 確認: domain-fintech（トランザクションの要件）
    ↑ 確認: SLA（可用性の要件）
```

| 問い | たどる先 | 問うこと |
|----------|----------|-----|
| リトライのポリシー | domain-* | リトライで許容できるレイテンシはどれくらいか。 |
| ユーザー体験 | domain-* | ユーザーにどんなメッセージを見せるべきか。 |
| コンプライアンス | domain-* | 監査のために何を記録する必要があるか。 |

---

## 下流へたどる ↓

実装（レイヤー 1）へ:

```
"型付きエラーが必要"
    ↓ m06-error-handling: ライブラリには thiserror
    ↓ m04-zero-cost: エラー enum の設計

"エラーのコンテキストが必要"
    ↓ m06-error-handling: anyhow::Context
    ↓ ロギング: フィールド付きの tracing

"リトライのロジックが必要"
    ↓ m07-concurrency: 非同期のリトライパターン
    ↓ crate: tokio-retry, backoff
```

---

## クイックリファレンス

| 回復パターン | いつ使うか | 実装 |
|------------------|------|----------------|
| リトライ | 一時的な失敗 | 指数バックオフ |
| フォールバック | 縮退モード | キャッシュ値/デフォルト値 |
| サーキットブレーカー | 連鎖的な障害 | failsafe-rs |
| タイムアウト | 遅い処理 | `tokio::time::timeout` |
| バルクヘッド | 分離 | スレッドプールを分ける |

## エラーの階層

```rust
#[derive(thiserror::Error, Debug)]
pub enum AppError {
    // ユーザー向け
    #[error("Invalid input: {0}")]
    Validation(String),

    // 一時的（リトライ可能）
    #[error("Service temporarily unavailable")]
    ServiceUnavailable(#[source] reqwest::Error),

    // 内部（詳細はログに残し、ユーザーには汎用メッセージを見せる）
    #[error("Internal error")]
    Internal(#[source] anyhow::Error),
}

impl AppError {
    pub fn is_retryable(&self) -> bool {
        matches!(self, Self::ServiceUnavailable(_))
    }
}
```

## リトライのパターン

```rust
use tokio_retry::{Retry, strategy::ExponentialBackoff};

async fn with_retry<F, T, E>(f: F) -> Result<T, E>
where
    F: Fn() -> impl Future<Output = Result<T, E>>,
    E: std::fmt::Debug,
{
    let strategy = ExponentialBackoff::from_millis(100)
        .max_delay(Duration::from_secs(10))
        .take(5);

    Retry::spawn(strategy, || f()).await
}
```

---

## よくある間違い

| 間違い | なぜ問題か | より良い方法 |
|---------|-----------|--------|
| すべてに同じエラーを使う | 取るべき行動が分からない | 対象者ごとに分類する |
| 何でもリトライする | リソースの無駄 | 一時的なエラーだけをリトライする |
| 無限にリトライする | 自分自身への DoS になる | 最大試行回数 + バックオフ |
| 内部エラーをそのまま見せる | セキュリティ上のリスク | ユーザー向けのメッセージにする |
| コンテキストがない | デバッグが難しい | 随所で .context() を使う |

---

## アンチパターン

| アンチパターン | なぜ悪いか | より良い方法 |
|--------------|---------|--------|
| 文字列のエラー | 構造がない | thiserror の型 |
| 回復可能なのに panic! する | ユーザー体験が悪い | コンテキスト付きの Result |
| エラーを無視する | 失敗に気づけない | ログに残すか伝播させる |
| どこでも Box<dyn Error> | 型情報が失われる | thiserror |
| 正常系でエラーを起こす | 性能 | 早期に検証する |

---

## 関連スキル

| 状況 | 参照先 |
|------|-----|
| エラー処理の基本 | m06-error-handling |
| リトライの実装 | m07-concurrency |
| ドメインモデリング | m09-domain |
| ユーザー向け API | domain-* |

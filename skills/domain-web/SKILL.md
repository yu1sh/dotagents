---
name: domain-web
description: "Web サービスを作るときに使う。キーワード: web server, HTTP, REST API, GraphQL, WebSocket, axum, actix, warp, rocket, tower, hyper, reqwest, middleware, router, handler, extractor, state management, authentication, authorization, JWT, session, cookie, CORS, rate limiting, Web 開発, HTTP サービス, API 設計, ミドルウェア, ルーティング"
globs: ["**/Cargo.toml"]
user-invocable: false
---

# Web ドメイン

> **レイヤー 3: ドメイン制約**

## ドメイン制約 → 設計への含意

| ドメインの規則 | 設計上の制約 | Rust での含意 |
|-------------|-------------------|------------------|
| ステートレスな HTTP | リクエストローカルなグローバルを持たない | 状態は extractor で受け取る |
| 並行性 | 多数の接続を扱う | 非同期、Send + Sync |
| レイテンシ SLA | 速い応答 | 効率的な所有権 |
| セキュリティ | 入力の検証 | 型安全な extractor |
| オブザーバビリティ | リクエストのトレーシング | tracing + tower のレイヤー |

---

## 重要な制約

### デフォルトで非同期

```
RULE: Web ハンドラーはブロックしてはならない
WHY: 1 つのタスクをブロックすると多数のリクエストがブロックされる
RUST: async/await、CPU 処理には spawn_blocking
```

### 状態管理

```
RULE: 共有状態はスレッド安全でなければならない
WHY: ハンドラーはどのスレッドでも動く
RUST: Arc<T>、可変なら Arc<RwLock<T>>
```

### リクエストのライフサイクル

```
RULE: リソースはリクエストの間だけ存在する
WHY: メモリ管理、リークの防止
RUST: extractor、適切な所有権
```

---

## 下位への追跡 ↓

制約から設計（レイヤー 2）へ:

```
"アプリケーション全体の共有状態が必要"
    ↓ m07-concurrency: スレッド安全な共有に Arc を使う
    ↓ m02-resource: 可変な状態には Arc<RwLock<T>>

"リクエストの検証が必要"
    ↓ m05-type-driven: 検証付きの extractor
    ↓ m06-error-handling: エラーには IntoResponse

"ミドルウェアスタックが必要"
    ↓ m12-lifecycle: Tower のレイヤー
    ↓ m04-zero-cost: トレイトによる合成
```

---

## フレームワークの比較

| フレームワーク | スタイル | 向いている用途 |
|-----------|-------|----------|
| axum | 関数型、tower | モダンな API |
| actix-web | アクターベース | 高性能 |
| warp | フィルターの合成 | 合成可能な API |
| rocket | マクロ駆動 | 迅速な開発 |

## 主要な crate

| 目的 | crate |
|---------|-------|
| HTTP サーバー | axum, actix-web |
| HTTP クライアント | reqwest |
| JSON | serde_json |
| 認証/JWT | jsonwebtoken |
| セッション | tower-sessions |
| データベース | sqlx, diesel |
| ミドルウェア | tower |

## 設計パターン

| パターン | 目的 | 実装 |
|---------|---------|----------------|
| Extractor | リクエストの解析 | `State(db)`, `Json(payload)` |
| エラーレスポンス | エラーの統一 | `impl IntoResponse` |
| ミドルウェア | 横断的関心事 | Tower のレイヤー |
| 共有状態 | アプリの設定 | `Arc<AppState>` |

## コードパターン: Axum ハンドラー

```rust
async fn handler(
    State(db): State<Arc<DbPool>>,
    Json(payload): Json<CreateUser>,
) -> Result<Json<User>, AppError> {
    let user = db.create_user(&payload).await?;
    Ok(Json(user))
}

// エラー処理
impl IntoResponse for AppError {
    fn into_response(self) -> Response {
        let (status, message) = match self {
            Self::NotFound => (StatusCode::NOT_FOUND, "Not found"),
            Self::Internal(_) => (StatusCode::INTERNAL_SERVER_ERROR, "Internal error"),
        };
        (status, Json(json!({"error": message}))).into_response()
    }
}
```

---

## よくある間違い

| 間違い | ドメイン違反 | 修正 |
|---------|-----------------|-----|
| ハンドラー内でブロックする | レイテンシの急上昇 | spawn_blocking |
| 状態に Rc を使う | Send + Sync でない | Arc を使う |
| 検証がない | セキュリティリスク | 型安全な extractor |
| エラーレスポンスがない | UX が悪い | IntoResponse を実装する |

---

## レイヤー 1 への追跡

| 制約 | レイヤー 2 のパターン | レイヤー 1 の実装 |
|------------|-----------------|------------------------|
| 非同期ハンドラー | async/await | tokio ランタイム |
| スレッド安全な状態 | 共有状態 | Arc<T>, Arc<RwLock<T>> |
| リクエストのライフサイクル | Extractor | From<Request> による所有権 |
| ミドルウェア | Tower のレイヤー | トレイトによる合成 |

---

## 関連スキル

| 状況 | 参照先 |
|------|-----|
| 非同期パターン | m07-concurrency |
| 状態管理 | [m02-resource](../rust-review/references/basics/m02-resource/guide.md) |
| エラー処理 | m06-error-handling |
| ミドルウェア設計 | m12-lifecycle |

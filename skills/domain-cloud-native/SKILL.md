---
name: domain-cloud-native
description: "クラウドネイティブなアプリを作るときに使う。キーワード: kubernetes, k8s, docker, container, grpc, tonic, microservice, service mesh, observability, tracing, metrics, health check, cloud, deployment, クラウドネイティブ, マイクロサービス, コンテナ"
user-invocable: false
---

# クラウドネイティブドメイン

> **レイヤー 3: ドメイン制約**

## ドメイン制約 → 設計への含意

| ドメインの規則 | 設計上の制約 | Rust での含意 |
|-------------|-------------------|------------------|
| 12-Factor | 設定は環境変数から | 環境変数ベースの設定 |
| オブザーバビリティ | メトリクスとトレース | tracing + opentelemetry |
| ヘルスチェック | Liveness/readiness | 専用のエンドポイント |
| グレースフルシャットダウン | きれいな終了 | シグナル処理 |
| ステートレスな水平スケール | インスタンスを交換可能にする | 永続状態は外部で管理する |
| コンテナとの相性 | 小さなバイナリ | リリース最適化 |

---

## 重要な制約

### ステートレスな設計

```
RULE: ステートレスなサービスは Pod の一時領域に永続状態を置かない。ステートフルなサービスは永続ボリュームや復旧手順を確認する
WHY: Pod はいつでも停止・再スケジュールされうる
RUST: 状態は外部に（Redis、DB）、static mut は使わない
```

### グレースフルシャットダウン

```
RULE: SIGTERM を処理し、接続をドレインする
WHY: ダウンタイムなしのデプロイ
RUST: tokio::signal + グレースフルシャットダウン
```

### オブザーバビリティ

```
RULE: すべてのリクエストを追跡可能にする
WHY: 分散システムのデバッグ
RUST: tracing の span、opentelemetry へのエクスポート
```

---

## 下位への追跡 ↓

制約から設計（レイヤー 2）へ:

```
"分散トレーシングが必要"
    ↓ m12-lifecycle: span のライフサイクル
    ↓ tracing + opentelemetry

"グレースフルシャットダウンが必要"
    ↓ m07-concurrency: シグナル処理
    ↓ m12-lifecycle: 接続のドレイン

"ヘルスチェックが必要"
    ↓ domain-web: HTTP エンドポイント
    ↓ m06-error-handling: ヘルスステータス
```

---

## 主要な crate

| 目的 | crate |
|---------|-------|
| gRPC | tonic |
| Kubernetes | kube, kube-runtime |
| Docker | bollard |
| トレーシング | tracing, opentelemetry |
| メトリクス | prometheus, metrics |
| 設定 | config, figment |
| ヘルス | HTTP エンドポイント |

## 設計パターン

| パターン | 目的 | 実装 |
|---------|---------|----------------|
| gRPC サービス | サービスメッシュ | tonic + tower |
| K8s オペレーター | カスタムリソース | kube-runtime Controller |
| オブザーバビリティ | デバッグ | tracing + OTEL |
| ヘルスチェック | オーケストレーション | `/health`, `/ready` |
| 設定 | 12-factor | 環境変数 + シークレット |

## コードパターン: グレースフルシャットダウン

```rust
use tokio::signal;

async fn run_server() -> anyhow::Result<()> {
    let app = Router::new()
        .route("/health", get(health))
        .route("/ready", get(ready));

    let addr = SocketAddr::from(([0, 0, 0, 0], 8080));

    axum::Server::bind(&addr)
        .serve(app.into_make_service())
        .with_graceful_shutdown(shutdown_signal())
        .await?;

    Ok(())
}

async fn shutdown_signal() {
    signal::ctrl_c().await.expect("failed to listen for ctrl+c");
    tracing::info!("shutdown signal received");
}
```

## ヘルスチェックのパターン

```rust
async fn health() -> StatusCode {
    StatusCode::OK
}

async fn ready(State(db): State<Arc<DbPool>>) -> StatusCode {
    match db.ping().await {
        Ok(_) => StatusCode::OK,
        Err(_) => StatusCode::SERVICE_UNAVAILABLE,
    }
}
```

---

## よくある間違い

| 間違い | ドメイン違反 | 修正 |
|---------|-----------------|-----|
| 一時領域だけに永続状態を持つ | 再配置で失われる | 外部ストレージ |
| SIGTERM を処理しない | 強制終了される | グレースフルシャットダウン |
| トレーシングがない | デバッグできない | tracing の span |
| 静的な設定 | 12-factor に反する | 環境変数 |

---

## レイヤー 1 への追跡

| 制約 | レイヤー 2 のパターン | レイヤー 1 の実装 |
|------------|-----------------|------------------------|
| ステートレス | 外部の状態 | 外部用の Arc<Client> |
| グレースフルシャットダウン | シグナル処理 | tokio::signal |
| トレーシング | span のライフサイクル | tracing + OTEL |
| ヘルスチェック | HTTP エンドポイント | 専用のルート |

---

## 関連スキル

| 状況 | 参照先 |
|------|-----|
| 非同期パターン | m07-concurrency |
| HTTP エンドポイント | domain-web |
| エラー処理 | m13-domain-error |
| リソースのライフサイクル | m12-lifecycle |

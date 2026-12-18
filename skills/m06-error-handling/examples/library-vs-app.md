# エラー処理: ライブラリとアプリケーション

## ライブラリのエラー設計

### 原則
1. **具体的なエラー型を定義する** - ライブラリでは `anyhow` を使わない
2. **std::error::Error を実装する** - 互換性のため
3. **エラーのバリアントを提供する** - 利用者がエラーでマッチできるようにする
4. **原因となるエラーを含める** - エラーの連鎖を可能にする
5. **`Send + Sync` にする** - 非同期との互換性のため

### 例: ライブラリのエラー型
```rust
// lib.rs
use thiserror::Error;

#[derive(Error, Debug)]
pub enum DatabaseError {
    #[error("connection failed: {host}:{port}")]
    ConnectionFailed {
        host: String,
        port: u16,
        #[source]
        source: std::io::Error,
    },

    #[error("query failed: {query}")]
    QueryFailed {
        query: String,
        #[source]
        source: SqlError,
    },

    #[error("record not found: {table}.{id}")]
    NotFound { table: String, id: String },

    #[error("constraint violation: {0}")]
    ConstraintViolation(String),
}

// 公開する Result エイリアス
pub type Result<T> = std::result::Result<T, DatabaseError>;

// ライブラリの関数
pub fn connect(host: &str, port: u16) -> Result<Connection> {
    // ...
}

pub fn query(conn: &Connection, sql: &str) -> Result<Rows> {
    // ...
}
```

### ライブラリ内でのエラーの使い方
```rust
impl Database {
    pub fn get_user(&self, id: &str) -> Result<User> {
        let rows = self.query(&format!("SELECT * FROM users WHERE id = '{}'", id))?;

        rows.first()
            .cloned()
            .ok_or_else(|| DatabaseError::NotFound {
                table: "users".to_string(),
                id: id.to_string(),
            })
    }
}
```

---

## アプリケーションのエラー設計

### 原則
1. **利便性のため anyhow を使う** - または独自の統一エラーを使う
2. **コンテキストを惜しまず追加する** - デバッグの助けになる
3. **境界でログを出す** - ライブラリ内ではログを出さない
4. **ユーザー向けのメッセージに変換する** - 表示用

### 例: アプリケーションのエラー処理
```rust
// main.rs
use anyhow::{Context, Result};
use tracing::{error, info};

async fn run_server() -> Result<()> {
    let config = load_config()
        .context("failed to load configuration")?;

    let db = Database::connect(&config.db_url)
        .await
        .context("failed to connect to database")?;

    let server = Server::new(config.port)
        .context("failed to create server")?;

    info!("Server starting on port {}", config.port);

    server.run(db).await
        .context("server error")?;

    Ok(())
}

#[tokio::main]
async fn main() {
    tracing_subscriber::init();

    if let Err(e) = run_server().await {
        error!("Application error: {:#}", e);
        std::process::exit(1);
    }
}
```

### ライブラリのエラーを変換する
```rust
use mylib::DatabaseError;

async fn get_user_handler(id: &str) -> Result<Response> {
    match db.get_user(id).await {
        Ok(user) => Ok(Response::json(user)),

        Err(DatabaseError::NotFound { .. }) => {
            Ok(Response::not_found("User not found"))
        }

        Err(DatabaseError::ConnectionFailed { .. }) => {
            error!("Database connection failed");
            Ok(Response::internal_error("Service unavailable"))
        }

        Err(e) => {
            error!("Database error: {}", e);
            Err(e.into())  // anyhow::Error に変換する
        }
    }
}
```

---

## エラー処理のレイヤー

```
┌─────────────────────────────────────┐
│     アプリケーション層               │
│  - anyhow か統一エラーを使う         │
│  - 境界でコンテキストを追加する      │
│  - エラーをログに出す                │
│  - ユーザー向けメッセージに変換する  │
└─────────────────────────────────────┘
                 │
                 │ 呼び出し
                 ▼
┌─────────────────────────────────────┐
│     サービス層                       │
│  - エラー型の間で変換する            │
│  - ビジネスのコンテキストを追加する  │
│  - 回復可能なエラーを処理する        │
└─────────────────────────────────────┘
                 │
                 │ 呼び出し
                 ▼
┌─────────────────────────────────────┐
│     ライブラリ層                     │
│  - 具体的なエラー型を定義する        │
│  - thiserror を使う                  │
│  - 原因となるエラーを含める          │
│  - ログは出さない                    │
└─────────────────────────────────────┘
```

---

## 実践例

### HTTP API のエラーレスポンス
```rust
use axum::{response::IntoResponse, http::StatusCode};
use serde::Serialize;

#[derive(Serialize)]
struct ErrorResponse {
    error: String,
    code: String,
}

enum AppError {
    NotFound(String),
    BadRequest(String),
    Internal(anyhow::Error),
}

impl IntoResponse for AppError {
    fn into_response(self) -> axum::response::Response {
        let (status, error, code) = match self {
            AppError::NotFound(msg) => {
                (StatusCode::NOT_FOUND, msg, "NOT_FOUND")
            }
            AppError::BadRequest(msg) => {
                (StatusCode::BAD_REQUEST, msg, "BAD_REQUEST")
            }
            AppError::Internal(e) => {
                tracing::error!("Internal error: {:#}", e);
                (
                    StatusCode::INTERNAL_SERVER_ERROR,
                    "Internal server error".to_string(),
                    "INTERNAL_ERROR",
                )
            }
        };

        let body = ErrorResponse {
            error,
            code: code.to_string(),
        };

        (status, axum::Json(body)).into_response()
    }
}
```

### CLI のエラー処理
```rust
use anyhow::{Context, Result};
use clap::Parser;

#[derive(Parser)]
struct Args {
    #[arg(short, long)]
    config: String,
}

fn main() {
    if let Err(e) = run() {
        eprintln!("Error: {:#}", e);
        std::process::exit(1);
    }
}

fn run() -> Result<()> {
    let args = Args::parse();

    let config = std::fs::read_to_string(&args.config)
        .context(format!("Failed to read config file: {}", args.config))?;

    let parsed: Config = toml::from_str(&config)
        .context("Failed to parse config file")?;

    process(parsed)?;

    println!("Done!");
    Ok(())
}
```

---

## エラー処理のテスト

### エラーケースのテスト
```rust
#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_not_found_error() {
        let result = db.get_user("nonexistent");

        assert!(matches!(
            result,
            Err(DatabaseError::NotFound { table, id })
            if table == "users" && id == "nonexistent"
        ));
    }

    #[test]
    fn test_error_message() {
        let err = DatabaseError::NotFound {
            table: "users".to_string(),
            id: "123".to_string(),
        };

        assert_eq!(err.to_string(), "record not found: users.123");
    }

    #[test]
    fn test_error_chain() {
        let io_err = std::io::Error::new(
            std::io::ErrorKind::ConnectionRefused,
            "connection refused"
        );

        let err = DatabaseError::ConnectionFailed {
            host: "localhost".to_string(),
            port: 5432,
            source: io_err,
        };

        // 原因が保持されていることを確認する
        assert!(err.source().is_some());
    }
}
```

### anyhow を使ったテスト
```rust
#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_with_context() -> anyhow::Result<()> {
        let result = process("valid input")?;
        assert_eq!(result, expected);
        Ok(())
    }

    #[test]
    fn test_error_context() {
        let err = process("invalid")
            .context("processing failed")
            .unwrap_err();

        // エラーの連鎖に期待するテキストが含まれることを確認する
        let chain = format!("{:#}", err);
        assert!(chain.contains("processing failed"));
    }
}
```

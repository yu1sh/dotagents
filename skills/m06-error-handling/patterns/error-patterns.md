# エラー処理のパターン

## ? 演算子

### 基本的な使い方
```rust
fn read_config() -> Result<Config, io::Error> {
    let content = std::fs::read_to_string("config.toml")?;
    let config: Config = toml::from_str(&content)?;  // From の実装が必要
    Ok(config)
}
```

### 異なるエラー型がある場合
```rust
use std::error::Error;

// 手早いプロトタイピングには Box<dyn Error>
fn process() -> Result<(), Box<dyn Error>> {
    let file = std::fs::read_to_string("data.txt")?;
    let num: i32 = file.trim().parse()?;  // 異なるエラー型
    Ok(())
}
```

### From によるカスタム変換
```rust
#[derive(Debug)]
enum MyError {
    Io(std::io::Error),
    Parse(std::num::ParseIntError),
}

impl From<std::io::Error> for MyError {
    fn from(err: std::io::Error) -> Self {
        MyError::Io(err)
    }
}

impl From<std::num::ParseIntError> for MyError {
    fn from(err: std::num::ParseIntError) -> Self {
        MyError::Parse(err)
    }
}

fn process() -> Result<i32, MyError> {
    let content = std::fs::read_to_string("num.txt")?;  // 自動で変換される
    let num: i32 = content.trim().parse()?;  // 自動で変換される
    Ok(num)
}
```

---

## エラー型の設計

### 単純な enum のエラー
```rust
#[derive(Debug, Clone, PartialEq)]
pub enum ConfigError {
    NotFound,
    InvalidFormat,
    MissingField(String),
}

impl std::fmt::Display for ConfigError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            ConfigError::NotFound => write!(f, "configuration file not found"),
            ConfigError::InvalidFormat => write!(f, "invalid configuration format"),
            ConfigError::MissingField(field) => write!(f, "missing field: {}", field),
        }
    }
}

impl std::error::Error for ConfigError {}
```

### 原因を持つエラー（ラップ）
```rust
#[derive(Debug)]
pub struct AppError {
    kind: AppErrorKind,
    source: Option<Box<dyn std::error::Error + Send + Sync>>,
}

#[derive(Debug, Clone, Copy)]
pub enum AppErrorKind {
    Config,
    Database,
    Network,
}

impl std::fmt::Display for AppError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self.kind {
            AppErrorKind::Config => write!(f, "configuration error"),
            AppErrorKind::Database => write!(f, "database error"),
            AppErrorKind::Network => write!(f, "network error"),
        }
    }
}

impl std::error::Error for AppError {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        self.source.as_ref().map(|e| e.as_ref() as _)
    }
}
```

---

## thiserror を使う

### 基本的な使い方
```rust
use thiserror::Error;

#[derive(Error, Debug)]
pub enum DataError {
    #[error("file not found: {path}")]
    NotFound { path: String },

    #[error("invalid data format")]
    InvalidFormat,

    #[error("IO error")]
    Io(#[from] std::io::Error),

    #[error("parse error: {0}")]
    Parse(#[from] std::num::ParseIntError),
}

// 使用例
fn load_data(path: &str) -> Result<Data, DataError> {
    let content = std::fs::read_to_string(path)
        .map_err(|_| DataError::NotFound { path: path.to_string() })?;
    let num: i32 = content.trim().parse()?;  // #[from] により自動で変換される
    Ok(Data { value: num })
}
```

### 透過的なラッパー
```rust
use thiserror::Error;

#[derive(Error, Debug)]
#[error(transparent)]
pub struct MyError(#[from] InnerError);

// newtype のエラーラッパーに便利
```

---

## anyhow を使う

### アプリケーション向け
```rust
use anyhow::{Context, Result, bail, ensure};

fn process_file(path: &str) -> Result<Data> {
    let content = std::fs::read_to_string(path)
        .context("failed to read config file")?;

    ensure!(!content.is_empty(), "config file is empty");

    let data: Data = serde_json::from_str(&content)
        .context("failed to parse JSON")?;

    if data.version < 1 {
        bail!("unsupported config version: {}", data.version);
    }

    Ok(data)
}

fn main() -> Result<()> {
    let data = process_file("config.json")
        .context("failed to load configuration")?;
    Ok(())
}
```

### エラーの連鎖
```rust
use anyhow::{Context, Result};

fn deep_function() -> Result<()> {
    std::fs::read_to_string("missing.txt")
        .context("failed to read file")?;
    Ok(())
}

fn middle_function() -> Result<()> {
    deep_function()
        .context("failed in deep function")?;
    Ok(())
}

fn top_function() -> Result<()> {
    middle_function()
        .context("failed in middle function")?;
    Ok(())
}

// エラー出力は連鎖全体を表示する:
// Error: failed in middle function
// Caused by:
//     0: failed in deep function
//     1: failed to read file
//     2: No such file or directory (os error 2)
```

---

## Option の扱い

### Option を Result に変換する
```rust
fn find_user(id: u32) -> Option<User> { ... }

// 静的なエラーには ok_or を使う
fn get_user(id: u32) -> Result<User, &'static str> {
    find_user(id).ok_or("user not found")
}

// 動的なエラーには ok_or_else を使う
fn get_user(id: u32) -> Result<User, String> {
    find_user(id).ok_or_else(|| format!("user {} not found", id))
}
```

### Option をつなぐ
```rust
fn get_nested_value(data: &Data) -> Option<&str> {
    data.config
        .as_ref()?
        .nested
        .as_ref()?
        .value
        .as_deref()
}

// and_then を使った同等のコード
fn get_nested_value(data: &Data) -> Option<&str> {
    data.config
        .as_ref()
        .and_then(|c| c.nested.as_ref())
        .and_then(|n| n.value.as_deref())
}
```

---

## パターン: Result のコンビネータ

### map と map_err
```rust
fn parse_port(s: &str) -> Result<u16, ParseError> {
    s.parse::<u16>()
        .map_err(|e| ParseError::InvalidPort(e))
}

fn get_url(config: &Config) -> Result<String, Error> {
    config.url()
        .map(|u| format!("https://{}", u))
}
```

### and_then（flatMap）
```rust
fn validate_and_save(input: &str) -> Result<(), Error> {
    validate(input)
        .and_then(|valid| save(valid))
        .and_then(|saved| notify(saved))
}
```

### unwrap_or と unwrap_or_else
```rust
// デフォルト値
let port = config.port().unwrap_or(8080);

// 計算によるデフォルト値
let port = config.port().unwrap_or_else(|| find_free_port());

// Result のデフォルト
let data = load_data().unwrap_or_default();
```

---

## パターン: 早期リターンとコンビネータ

### 早期リターンのスタイル
```rust
fn process(input: &str) -> Result<Output, Error> {
    let step1 = validate(input)?;
    if !step1.is_valid {
        return Err(Error::Invalid);
    }

    let step2 = transform(step1)?;
    let step3 = save(step2)?;

    Ok(step3)
}
```

### コンビネータのスタイル
```rust
fn process(input: &str) -> Result<Output, Error> {
    validate(input)
        .and_then(|s| {
            if s.is_valid {
                Ok(s)
            } else {
                Err(Error::Invalid)
            }
        })
        .and_then(transform)
        .and_then(save)
}
```

### 使い分け

| スタイル | 向いている場面 |
|-------|-----------|
| 早期リターン（`?`） | ほとんどの場合。流れが明確 |
| コンビネータ | 関数型のパイプライン、ワンライナー |
| match | エラーでの複雑な分岐 |

---

## パニックと Result

### パニックしてよい場合
```rust
// 1. 回復不能なプログラマのエラー
fn get_config() -> &'static Config {
    CONFIG.get().expect("config must be initialized")
}

// 2. テスト内
#[test]
fn test_parsing() {
    let result = parse("valid").unwrap();  // テストでは OK
    assert_eq!(result, expected);
}

// 3. プロトタイプ/サンプル
fn main() {
    let data = load().unwrap();  // 手早いサンプルなら OK
}
```

### Result を返すべき場合
```rust
// 1. あらゆる I/O 操作
fn read_file(path: &str) -> Result<String, io::Error>

// 2. ユーザー入力の検証
fn parse_port(s: &str) -> Result<u16, ParseError>

// 3. ネットワーク操作
async fn fetch(url: &str) -> Result<Response, Error>

// 4. 実行時に失敗しうるすべての処理
fn connect(addr: &str) -> Result<Connection, Error>
```

---

## エラーのコンテキストのベストプラクティス

### 境界でコンテキストを追加する
```rust
fn load_user_config(user_id: u64) -> Result<Config, Error> {
    let path = format!("/home/{}/config.toml", user_id);

    std::fs::read_to_string(&path)
        .context(format!("failed to read config for user {}", user_id))?
        // NOT: .context("failed to read file")  // 一般的すぎる

    // ...
}
```

### 関連するデータを含める
```rust
// Good: 問題のある値を含めている
fn parse_age(s: &str) -> Result<u8, Error> {
    s.parse()
        .context(format!("invalid age value: '{}'", s))
}

// Bad: 何が失敗したかのコンテキストがない
fn parse_age(s: &str) -> Result<u8, Error> {
    s.parse()
        .context("parse error")
}
```

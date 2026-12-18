# Rust のよくあるアンチパターンと間違い

## 所有権（ownership）のアンチパターン

### 1. 何でも clone する

```rust
// アンチパターン: 借用チェッカーを避けるために clone する
fn process(data: Vec<String>) {
    for item in data.clone() {  // 不要な clone
        println!("{}", item);
    }
    use_data(data);
}

// 改善: 所有権が不要なら借用する
fn process(data: Vec<String>) {
    for item in &data {  // 代わりに借用する
        println!("{}", item);
    }
    use_data(data);
}
```

### 2. 不要な Box

```rust
// アンチパターン: 何でも Box に入れる
fn get_value() -> Box<String> {
    Box::new(String::from("hello"))
}

// 改善: 値を直接返す
fn get_value() -> String {
    String::from("hello")
}
```

### 3. 参照を長く保持しすぎる

```rust
// アンチパターン: 借用がミューテーションを妨げる
let mut data = vec![1, 2, 3];
let first = &data[0];
data.push(4);  // エラー: data は借用中
println!("{}", first);

// 改善: 借用のスコープを絞る
let mut data = vec![1, 2, 3];
let first = data[0];  // 値をコピーする
data.push(4);  // OK
println!("{}", first);
```

---

## エラー処理のアンチパターン

### 4. どこでも unwrap

```rust
// アンチパターン: エラーでクラッシュする
fn process_file(path: &str) {
    let content = std::fs::read_to_string(path).unwrap();
    let config: Config = toml::from_str(&content).unwrap();
}

// 改善: エラーを伝播する
fn process_file(path: &str) -> Result<Config, Error> {
    let content = std::fs::read_to_string(path)?;
    let config: Config = toml::from_str(&content)?;
    Ok(config)
}
```

### 5. エラーの無視

```rust
// アンチパターン: 黙って失敗する
let _ = file.write_all(data);

// 改善: 処理するか伝播する
file.write_all(data)?;
// 最低でもエラーをログに出す
if let Err(e) = file.write_all(data) {
    eprintln!("Warning: failed to write: {}", e);
}
```

### 6. ライブラリコードでのパニック

```rust
// アンチパターン: ライブラリがパニックする
pub fn parse(input: &str) -> Data {
    if input.is_empty() {
        panic!("input cannot be empty");
    }
    // ...
}

// 改善: Result を返す
pub fn parse(input: &str) -> Result<Data, ParseError> {
    if input.is_empty() {
        return Err(ParseError::EmptyInput);
    }
    // ...
}
```

---

## 文字列のアンチパターン

### 7. &str の代わりに String

```rust
// アンチパターン: アロケーションを強制する
fn greet(name: String) {
    println!("Hello, {}", name);
}

greet("world".to_string());  // アロケーション

// 改善: &str を受け取る
fn greet(name: &str) {
    println!("Hello, {}", name);
}

greet("world");  // アロケーションなし
```

### 8. 単純な連結に format を使う

```rust
// アンチパターン: format のオーバーヘッド
let greeting = format!("{}{}", "Hello, ", name);

// 単純な場合の改善: push_str
let mut greeting = String::from("Hello, ");
greeting.push_str(name);

// または String + &str には + を使う
let greeting = String::from("Hello, ") + name;
```

### 9. 文字列操作の繰り返し

```rust
// アンチパターン: O(n²) のアロケーション
let mut result = String::new();
for word in words {
    result = result + word + " ";
}

// 改善: join
let result = words.join(" ");

// または with_capacity + push_str
let mut result = String::with_capacity(total_len);
for word in words {
    result.push_str(word);
    result.push(' ');
}
```

---

## コレクションのアンチパターン

### 10. イテレータの代わりにインデックス

```rust
// アンチパターン: 境界チェックのオーバーヘッド
for i in 0..vec.len() {
    process(vec[i]);
}

// 改善: イテレータ
for item in &vec {
    process(item);
}
```

### 11. collect してから反復する

```rust
// アンチパターン: 不要なアロケーション
let filtered: Vec<_> = items.iter().filter(|x| x.valid).collect();
for item in filtered {
    process(item);
}

// 改善: イテレータをつなぐ
for item in items.iter().filter(|x| x.valid) {
    process(item);
}
```

### 12. コレクション型の選択ミス

```rust
// アンチパターン: 頻繁な所属判定に Vec を使う
let allowed: Vec<&str> = vec!["a", "b", "c"];
if allowed.contains(&input) { ... }  // O(n)

// 改善: 所属判定には HashSet
use std::collections::HashSet;
let allowed: HashSet<&str> = ["a", "b", "c"].into();
if allowed.contains(input) { ... }  // O(1)
```

---

## 並行性（concurrency）のアンチパターン

### 13. 読み取りが多いデータに Mutex

```rust
// アンチパターン: ほぼ読み取りなのに Mutex
let data = Arc::new(Mutex::new(config));
// 読み取り側同士が互いをブロックする

// 改善: 読み取りが多いワークロードには RwLock
let data = Arc::new(RwLock::new(config));
// 複数の読み取り側が並列に進める
```

### 14. await をまたいでロックを保持する

```rust
// アンチパターン: await をまたいでロックを保持
async fn bad() {
    let guard = mutex.lock().unwrap();
    some_async_op().await;  // ロックを保持したまま!
    use(guard);
}

// 改善: ロックのスコープを絞る
async fn good() {
    let value = {
        let guard = mutex.lock().unwrap();
        guard.clone()
    };  // ロック解放
    some_async_op().await;
    use(value);
}
```

### 15. 非同期（async）内でのブロッキング

```rust
// アンチパターン: async 内でブロッキング呼び出し
async fn bad() {
    std::thread::sleep(Duration::from_secs(1));  // エグゼキュータをブロックする!
}

// 改善: 非同期の sleep
async fn good() {
    tokio::time::sleep(Duration::from_secs(1)).await;
}

// CPU 処理には spawn_blocking
async fn compute() {
    tokio::task::spawn_blocking(|| heavy_work()).await
}
```

---

## 型システムのアンチパターン

### 16. 文字列型だらけ（Stringly Typed）

```rust
// アンチパターン: 何でも文字列
fn connect(host: &str, port: &str, timeout: &str) { ... }
connect("8080", "localhost", "30");  // 順序が違う!

// 改善: 強い型
struct Host(String);
struct Port(u16);
struct Timeout(Duration);

fn connect(host: Host, port: Port, timeout: Timeout) { ... }
```

### 17. bool パラメータ

```rust
// アンチパターン: true は何を意味するのか?
fn fetch(url: &str, use_cache: bool, validate_ssl: bool) { ... }
fetch("https://...", true, false);  // 不明瞭

// 改善: ビルダーまたは名前付きパラメータ
struct FetchOptions {
    use_cache: bool,
    validate_ssl: bool,
}

fn fetch(url: &str, options: FetchOptions) { ... }
fetch("https://...", FetchOptions {
    use_cache: true,
    validate_ssl: false,
});
```

### 18. Option<Option<T>>

```rust
// アンチパターン: ネストした Option
fn find(id: u32) -> Option<Option<User>> { ... }
// None と Some(None) は何が違うのか?

// 改善: Result または独自の enum を使う
enum FindResult {
    Found(User),
    NotFound,
    Error(String),
}
```

---

## API 設計のアンチパターン

### 19. 不要に所有権を取る

```rust
// アンチパターン: 所有権は不要なのに取っている
fn validate(config: Config) -> bool {
    config.timeout > 0 && config.retries >= 0
}

// 改善: 借用する
fn validate(config: &Config) -> bool {
    config.timeout > 0 && config.retries >= 0
}
```

### 20. 一時値への参照を返す

```rust
// アンチパターン: 成立しないライフタイム
fn get_default() -> &str {
    let s = String::from("default");
    &s  // エラー: s は破棄される
}

// 改善: 所有値を返す
fn get_default() -> String {
    String::from("default")
}

// または static を返す
fn get_default() -> &'static str {
    "default"
}
```

### 21. 過度にジェネリックな関数

```rust
// アンチパターン: 単純な関数に複雑なジェネリクス
fn process<T, U, V>(input: T) -> V
where
    T: Into<U>,
    U: AsRef<str> + Clone,
    V: From<String>,
{ ... }

// 改善: ジェネリクスが不要なら具象型
fn process(input: &str) -> String { ... }
```

---

## マクロのアンチパターン

### 22. 関数で済むのにマクロを使う

```rust
// アンチパターン: 単純な処理にマクロ
macro_rules! add {
    ($a:expr, $b:expr) => { $a + $b };
}

// 改善: 関数を使えばよい
fn add(a: i32, b: i32) -> i32 { a + b }
```

### 23. テストのない複雑なマクロ

```rust
// アンチパターン: テストのない複雑なマクロ
macro_rules! define_api {
    // ... 100 行のマクロコード ...
}

// 改善: マクロの出力をテストする
#[test]
fn test_macro_expansion() {
    // cargo-expand または trybuild を使う
}
```

---

## クイックリファレンス

| アンチパターン | 改善案 |
|--------------|-------------------|
| どこでも clone | 可能なら借用する |
| どこでも unwrap | `?` で伝播する |
| `String` パラメータ | `&str` パラメータ |
| インデックスのループ | イテレータのループ |
| collect してから処理 | イテレータをつなぐ |
| 読み取りに Mutex | 読み取りが多いなら RwLock |
| await をまたぐロック | ロックのスコープを絞る |
| async 内のブロッキング | spawn_blocking |
| 文字列型だらけ | 強い型 |
| bool パラメータ | ビルダーまたは enum |

# 所有権のベストプラクティス

## API 設計パターン

### 1. 所有権より借用を優先する

```rust
// BAD: 不必要に所有権を取る
fn print_name(name: String) {
    println!("Name: {}", name);
}

// GOOD: 代わりに借用する
fn print_name(name: &str) {
    println!("Name: {}", name);
}

// 呼び出し側の利点:
let name = String::from("Alice");
print_name(&name);  // name を再利用できる
print_name(&name);  // まだ有効
```

### 2. コンストラクタは所有された値を返す

```rust
// GOOD: 所有された値を返す
impl User {
    fn new(name: &str) -> Self {
        User {
            name: name.to_string(),
        }
    }
}

// GOOD: 柔軟性のため Into<String> を受け取る
impl User {
    fn new(name: impl Into<String>) -> Self {
        User {
            name: name.into(),
        }
    }
}

// 使用例:
let u1 = User::new("Alice");        // &str
let u2 = User::new(String::from("Bob"));  // String
```

### 3. ジェネリックな借用には AsRef を使う

```rust
// GOOD: &str と String の両方を受け取れる
fn process<S: AsRef<str>>(input: S) {
    let s = input.as_ref();
    println!("{}", s);
}

process("literal");           // &str
process(String::from("owned")); // String
process(&String::from("ref")); // &String
```

### 4. Clone-on-Write には Cow を使う

```rust
use std::borrow::Cow;

// 可能なら借用を、必要なら所有された値を返す
fn maybe_modify(s: &str, uppercase: bool) -> Cow<'_, str> {
    if uppercase {
        Cow::Owned(s.to_uppercase())  // 確保が発生する
    } else {
        Cow::Borrowed(s)  // ゼロコスト
    }
}

let input = "hello";
let result = maybe_modify(input, false);
// result は借用で、確保は発生しない
```

---

## 構造体の設計パターン

### 1. 所有されたフィールドと参照

```rust
// ほとんどの場合は所有されたフィールドを使う
struct User {
    name: String,
    email: String,
}

// ライフタイムが明確な場合にだけ参照を使う
struct UserView<'a> {
    name: &'a str,
    email: &'a str,
}

// パターン: 効率のために、所有データ + ビューを併用する
impl User {
    fn view(&self) -> UserView<'_> {
        UserView {
            name: &self.name,
            email: &self.email,
        }
    }
}
```

### 2. 所有権を使ったビルダーパターン

```rust
#[derive(Default)]
struct RequestBuilder {
    url: Option<String>,
    method: Option<String>,
    body: Option<Vec<u8>>,
}

impl RequestBuilder {
    fn new() -> Self {
        Self::default()
    }

    // メソッドチェーンのため self を値で受け取る
    fn url(mut self, url: impl Into<String>) -> Self {
        self.url = Some(url.into());
        self
    }

    fn method(mut self, method: impl Into<String>) -> Self {
        self.method = Some(method.into());
        self
    }

    fn build(self) -> Result<Request, Error> {
        Ok(Request {
            url: self.url.ok_or(Error::MissingUrl)?,
            method: self.method.unwrap_or_else(|| "GET".to_string()),
            body: self.body.unwrap_or_default(),
        })
    }
}

// 使用例:
let req = RequestBuilder::new()
    .url("https://example.com")
    .method("POST")
    .build()?;
```

### 3. 必要なときは内部可変性を使う

```rust
use std::cell::RefCell;
use std::rc::Rc;

// シングルスレッド環境での共有可変状態
struct Counter {
    value: Rc<RefCell<u32>>,
}

impl Counter {
    fn new() -> Self {
        Counter {
            value: Rc::new(RefCell::new(0)),
        }
    }

    fn increment(&self) {
        *self.value.borrow_mut() += 1;
    }

    fn get(&self) -> u32 {
        *self.value.borrow()
    }

    fn clone_handle(&self) -> Self {
        Counter {
            value: Rc::clone(&self.value),
        }
    }
}
```

---

## コレクションのパターン

### 1. 効率的なイテレーション

```rust
let items = vec![1, 2, 3, 4, 5];

// 参照でイテレートする（ムーブしない）
for item in &items {
    println!("{}", item);
}

// 可変参照でイテレートする
for item in &mut items.clone() {
    *item *= 2;
}

// 使い終わったら into_iter で消費する
let sum: i32 = items.into_iter().sum();
```

### 2. 結果の収集

```rust
// 所有されたコレクションに収集する
let strings: Vec<String> = (0..5)
    .map(|i| format!("item_{}", i))
    .collect();

// 参照を収集する
let refs: Vec<&str> = strings.iter().map(|s| s.as_str()).collect();

// 変換しながら収集する
let result: Result<Vec<i32>, _> = ["1", "2", "3"]
    .iter()
    .map(|s| s.parse::<i32>())
    .collect();
```

### 3. マップには Entry API を使う

```rust
use std::collections::HashMap;

let mut map: HashMap<String, Vec<i32>> = HashMap::new();

// 効率的: 2 回検索しない
map.entry("key".to_string())
   .or_insert_with(Vec::new)
   .push(42);

// エントリの変更と組み合わせる
map.entry("key".to_string())
   .and_modify(|v| v.push(43))
   .or_insert_with(|| vec![43]);
```

---

## 所有権を踏まえたエラー処理

### 1. エラーにコンテキストを残す

```rust
use std::error::Error;
use std::fmt;

#[derive(Debug)]
struct ParseError {
    input: String,  // 問題のある入力を所有する
    message: String,
}

impl fmt::Display for ParseError {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "Failed to parse '{}': {}", self.input, self.message)
    }
}

fn parse(input: &str) -> Result<i32, ParseError> {
    input.parse().map_err(|_| ParseError {
        input: input.to_string(),  // エラーのコンテキストのためにクローンする
        message: "not a valid integer".to_string(),
    })
}
```

### 2. Result チェーンでの所有権

```rust
fn process_data(path: &str) -> Result<ProcessedData, Error> {
    let content = std::fs::read_to_string(path)?;  // 所有された String
    let parsed = parse_content(&content)?;          // 借用
    let processed = transform(parsed)?;             // 所有権がムーブする
    Ok(processed)                                   // 所有された値を返す
}
```

---

## 性能面の考慮事項

### 1. 不要なクローンを避ける

```rust
// BAD: 比較のためだけにクローンしている
fn contains_item(items: &[String], target: &str) -> bool {
    items.iter().any(|s| s.clone() == target)  // 不要なクローン
}

// GOOD: 参照どうしを比較する
fn contains_item(items: &[String], target: &str) -> bool {
    items.iter().any(|s| s == target)  // String は PartialEq<str> を実装している
}
```

### 2. 柔軟性のためスライスを使う

```rust
// BAD: Vec が必須になる
fn sum(numbers: &Vec<i32>) -> i32 {
    numbers.iter().sum()
}

// GOOD: 任意のスライスを受け取れる
fn sum(numbers: &[i32]) -> i32 {
    numbers.iter().sum()
}

// これで次のすべてに使える:
sum(&vec![1, 2, 3]);     // Vec
sum(&[1, 2, 3]);         // 配列
sum(&array[1..3]);       // スライス
```

### 3. インプレースの変更

```rust
// BAD: 新しい String を確保する
fn make_uppercase(s: &str) -> String {
    s.to_uppercase()
}

// GOOD: データを所有しているなら、その場で変更する
fn make_uppercase(mut s: String) -> String {
    s.make_ascii_uppercase();  // ASCII ならインプレース
    s
}
```

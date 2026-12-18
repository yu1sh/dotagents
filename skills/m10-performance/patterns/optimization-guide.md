# Rust パフォーマンス最適化ガイド

## まずプロファイリング

### ツール
```bash
# CPU プロファイリング
cargo install flamegraph
cargo flamegraph --bin myapp

# メモリプロファイリング
cargo install cargo-instruments  # macOS
heaptrack ./target/release/myapp  # Linux

# ベンチマーク
cargo bench  # criterion を使う場合

# キャッシュ分析
valgrind --tool=cachegrind ./target/release/myapp
```

### Criterion ベンチマーク
```rust
use criterion::{criterion_group, criterion_main, Criterion};

fn benchmark_parse(c: &mut Criterion) {
    let input = "test data".repeat(1000);

    c.bench_function("parse_v1", |b| {
        b.iter(|| parse_v1(&input))
    });

    c.bench_function("parse_v2", |b| {
        b.iter(|| parse_v2(&input))
    });
}

criterion_group!(benches, benchmark_parse);
criterion_main!(benches);
```

---

## よく使う最適化

### 1. 不要なアロケーションを避ける

```rust
// 悪い例: 呼び出しのたびにアロケーションする
fn to_uppercase(s: &str) -> String {
    s.to_uppercase()
}

// 良い例: Cow を返し、必要なときだけアロケーションする
use std::borrow::Cow;

fn to_uppercase(s: &str) -> Cow<'_, str> {
    if s.chars().all(|c| c.is_uppercase()) {
        Cow::Borrowed(s)
    } else {
        Cow::Owned(s.to_uppercase())
    }
}
```

### 2. アロケーションを再利用する

```rust
// 悪い例: 反復のたびに新しい Vec を作る
for item in items {
    let mut buffer = Vec::new();
    process(&mut buffer, item);
}

// 良い例: バッファを再利用する
let mut buffer = Vec::new();
for item in items {
    buffer.clear();
    process(&mut buffer, item);
}
```

### 3. 適切なコレクションを使う

| 必要なこと | コレクション | 備考 |
|------|------------|-------|
| 順次アクセス | `Vec<T>` | キャッシュの局所性が最良 |
| キーによるランダムアクセス | `HashMap<K, V>` | O(1) の検索 |
| キーの順序付け | `BTreeMap<K, V>` | O(log n) の検索 |
| 小さな集合（20 未満） | `Vec<T>` + 線形探索 | オーバーヘッドが小さい |
| FIFO キュー | `VecDeque<T>` | 両端で O(1) の push/pop |

### 4. 容量を事前確保する

```rust
// 悪い例: 再アロケーションが何度も起きる
let mut v = Vec::new();
for i in 0..10000 {
    v.push(i);
}

// 良い例: アロケーションは 1 回だけ
let mut v = Vec::with_capacity(10000);
for i in 0..10000 {
    v.push(i);
}
```

---

## 文字列の最適化

### ループ内での文字列連結を避ける

```rust
// 悪い例: O(n²) 回のアロケーション
let mut result = String::new();
for s in strings {
    result = result + &s;
}

// 良い例: push_str なら O(n)
let mut result = String::new();
for s in strings {
    result.push_str(&s);
}

// より良い例: 容量を事前に計算する
let total_len: usize = strings.iter().map(|s| s.len()).sum();
let mut result = String::with_capacity(total_len);
for s in strings {
    result.push_str(&s);
}

// 最良: 単純なケースでは join を使う
let result = strings.join("");
```

### 可能なら &str を使う

```rust
// 悪い例: アロケーションが必要になる
fn greet(name: String) {
    println!("Hello, {}", name);
}

// 良い例: 借用するのでアロケーションなし
fn greet(name: &str) {
    println!("Hello, {}", name);
}

// どちらでも動く:
greet("world");                    // &str
greet(&String::from("world"));     // &String は &str に型強制される
```

---

## イテレータの最適化

### インデックスよりイテレータを使う

```rust
// 悪い例: アクセスのたびに境界チェックが入る
let mut sum = 0;
for i in 0..vec.len() {
    sum += vec[i];
}

// 良い例: 境界チェックなし
let sum: i32 = vec.iter().sum();

// 良い例: インデックスが必要な場合
for (i, item) in vec.iter().enumerate() {
    // ...
}
```

### 遅延評価

```rust
// イテレータは遅延評価される。計算は collect の時点で行われる
let result: Vec<_> = data
    .iter()
    .filter(|x| x.is_valid())
    .map(|x| x.process())
    .take(10)  // 10 件で止める
    .collect();
```

### 不要な collect を避ける

```rust
// 悪い例: 不要な中間アロケーション
let filtered: Vec<_> = items.iter().filter(|x| x.valid).collect();
let count = filtered.len();

// 良い例: アロケーションなし
let count = items.iter().filter(|x| x.valid).count();
```

---

## Rayon による並列化

```rust
use rayon::prelude::*;

// 逐次
let sum: i32 = (0..1_000_000).map(|x| x * x).sum();

// 並列（ワークスティーリングは自動）
let sum: i32 = (0..1_000_000).into_par_iter().map(|x| x * x).sum();

// チャンクサイズを指定した並列処理
let results: Vec<_> = data
    .par_chunks(1000)
    .map(|chunk| process_chunk(chunk))
    .collect();
```

---

## メモリレイアウト

### 適切な整数サイズを使う

```rust
// 値が小さいなら、より小さな型を使う
struct Item {
    count: u8,      // 0-255 なので u64 は不要
    flags: u8,      // 小さな enum
    id: u32,        // 40 億で足りるなら
}
```

### 構造体を効率よく詰める

```rust
// 悪い例: パディングのため 24 バイト
struct Bad {
    a: u8,   // 1 バイト + パディング 7
    b: u64,  // 8 バイト
    c: u8,   // 1 バイト + パディング 7
}

// 良い例: 16 バイト（または #[repr(packed)] を使う）
struct Good {
    b: u64,  // 8 バイト
    a: u8,   // 1 バイト
    c: u8,   // 1 バイト + パディング 6
}
```

### 大きな値は Box にする

```rust
// 大きな enum バリアントは領域を無駄にする
enum Message {
    Quit,
    Data([u8; 10000]),  // すべてのバリアントが 10000 バイト以上になる
}

// より良い例: 大きなバリアントを Box にする
enum Message {
    Quit,
    Data(Box<[u8; 10000]>),  // バリアントはポインタのサイズになる
}
```

---

## 非同期のパフォーマンス

### 非同期内でのブロッキングを避ける

```rust
// 悪い例: エグゼキュータをブロックする
async fn bad() {
    std::thread::sleep(Duration::from_secs(1));  // ブロックする
    std::fs::read_to_string("file.txt").unwrap();  // ブロックする
}

// 良い例: 非同期版を使う
async fn good() {
    tokio::time::sleep(Duration::from_secs(1)).await;
    tokio::fs::read_to_string("file.txt").await.unwrap();
}

// CPU 処理には spawn_blocking を使う
async fn compute() -> i32 {
    tokio::task::spawn_blocking(|| {
        heavy_computation()
    }).await.unwrap()
}
```

### 非同期 I/O をバッファリングする

```rust
use tokio::io::{AsyncBufReadExt, BufReader};

// 悪い例: 小さな読み込みが大量に発生する
async fn bad(file: File) {
    let mut byte = [0u8];
    while file.read(&mut byte).await.unwrap() > 0 {
        process(byte[0]);
    }
}

// 良い例: バッファ付きの読み込み
async fn good(file: File) {
    let reader = BufReader::new(file);
    let mut lines = reader.lines();
    while let Some(line) = lines.next_line().await.unwrap() {
        process(&line);
    }
}
```

---

## リリースビルドの最適化

### Cargo.toml の設定

```toml
[profile.release]
lto = true           # リンク時最適化
codegen-units = 1    # codegen unit を 1 つにする（コンパイルは遅くなるが、コードは速くなる）
panic = "abort"      # バイナリが小さくなる。アンワインドしない
strip = true         # シンボルを削除

[profile.release-fast]
inherits = "release"
opt-level = 3        # 最大限の最適化

[profile.release-small]
inherits = "release"
opt-level = "s"      # サイズを優先して最適化
```

### コンパイル時アサーション

```rust
// 実行時コストはゼロ
const _: () = assert!(std::mem::size_of::<MyStruct>() <= 64);
```

---

## チェックリスト

最適化する前に:
- [ ] プロファイルして実際のボトルネックを見つける
- [ ] 改善を測るベンチマークを用意する
- [ ] 最適化が複雑さに見合うか検討する

効果の出やすい施策:
- [ ] アロケーションを減らす（Cow、バッファの再利用）
- [ ] 適切なコレクションを使う
- [ ] with_capacity で事前確保する
- [ ] インデックスの代わりにイテレータを使う
- [ ] リリースビルドで LTO を有効にする
- [ ] 並列に処理できるワークロードには rayon を使う

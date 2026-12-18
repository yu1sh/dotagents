# 並行性: 他言語との比較

## Rust と Go

### 並行性モデル

| 観点 | Rust | Go |
|--------|------|-----|
| モデル | 所有権 + Send/Sync | CSP（Communicating Sequential Processes） |
| プリミティブ | Arc, Mutex, チャネル | goroutine, チャネル |
| 安全性 | コンパイル時 | 実行時（race detector） |
| 非同期 | async/await + ランタイム | 組み込みのスケジューラ |

### goroutine と Rust のタスク

```rust
// Rust: スレッド安全性が明示的
use std::sync::Arc;
use tokio::sync::Mutex;

let data = Arc::new(Mutex::new(vec![]));
let data_clone = Arc::clone(&data);

tokio::spawn(async move {
    let mut guard = data_clone.lock().await;
    guard.push(1);  // 安全: Mutex がアクセスを保護する
});

// Go: 暗黙の共有（競合の可能性）
// data := []int{}
// go func() {
//     data = append(data, 1)  // 競合状態!
// }()
```

### チャネルの比較

```rust
// Rust: 所有権を伴う型付きチャネル
use tokio::sync::mpsc;

let (tx, mut rx) = mpsc::channel::<String>(100);

tokio::spawn(async move {
    tx.send("hello".to_string()).await.unwrap();
    // tx はムーブされており、他の場所では使えない
});

// Go: チャネルはより柔軟だが安全性は低い
// ch := make(chan string, 100)
// go func() {
//     ch <- "hello"
//     // ch はどこでも使えてしまう
// }()
```

---

## Rust と Java

### スレッド安全性のモデル

| 観点 | Rust | Java |
|--------|------|------|
| 安全性 | コンパイル時（Send/Sync） | 実行時（synchronized, volatile） |
| Null | null なし（Option） | NullPointerException のリスク |
| ロック | RAII（drop で解放） | try-finally または try-with-resources |
| メモリ | GC なし | stop-the-world を伴う GC |

### 同期の比較

```rust
// Rust: ロックがデータに結び付いている
use std::sync::Mutex;

let data = Mutex::new(vec![1, 2, 3]);
{
    let mut guard = data.lock().unwrap();
    guard.push(4);
}  // ロックは自動的に解放される

// Java: ロックとデータが別々
// List<Integer> data = new ArrayList<>();
// synchronized(data) {
//     data.add(4);
// }  // 他の場所で同期を忘れやすい
```

### スレッドプールの比較

```rust
// Rust: データ並列には rayon
use rayon::prelude::*;

let sum: i32 = (0..1000)
    .into_par_iter()
    .map(|x| x * x)
    .sum();

// Java: Stream API
// int sum = IntStream.range(0, 1000)
//     .parallel()
//     .map(x -> x * x)
//     .sum();
```

---

## Rust と C++

### 安全性の保証

| 観点 | Rust | C++ |
|--------|------|-----|
| データ競合 | コンパイル時に防ぐ | 未定義動作（UB） |
| デッドロック | 防がない（C++ と同じ） | 防がない |
| スレッド安全性 | Send/Sync トレイト | 慣習のみ |
| メモリオーダリング | 明示的な Ordering enum | memory_order enum |

### アトミックの比較

```rust
// Rust: メモリオーダリングが明確
use std::sync::atomic::{AtomicI32, Ordering};

let counter = AtomicI32::new(0);
counter.fetch_add(1, Ordering::SeqCst);
let value = counter.load(Ordering::Acquire);

// C++: 似ているが安全性の保証はない
// std::atomic<int> counter{0};
// counter.fetch_add(1, std::memory_order_seq_cst);
// int value = counter.load(std::memory_order_acquire);
```

### Mutex の比較

```rust
// Rust: データは Mutex で保護される
use std::sync::Mutex;

struct SafeCounter {
    count: Mutex<i32>,  // Mutex がデータを内包する
}

impl SafeCounter {
    fn increment(&self) {
        *self.count.lock().unwrap() += 1;
    }
}

// C++: mutex がデータと別（間違いやすい）
// class Counter {
//     std::mutex mtx;
//     int count;  // 型システムでは保護されない
// public:
//     void increment() {
//         std::lock_guard<std::mutex> lock(mtx);
//         count++;
//     }
//     void unsafe_increment() {
//         count++;  // コンパイルは通る。だが誤り。
//     }
// };
```

---

## 非同期モデルの比較

| 言語 | モデル | ランタイム |
|----------|-------|---------|
| Rust | async/await、ゼロコスト | tokio, async-std（自分で選ぶ） |
| Go | goroutine | 組み込みのスケジューラ |
| JavaScript | async/await, Promise | イベントループ（シングルスレッド） |
| Python | async/await | asyncio（シングルスレッド） |
| Java | CompletableFuture, 仮想スレッド | ForkJoinPool, Loom |

### Rust と JavaScript の非同期

```rust
// Rust: 非同期には明示的なランタイムが必要で、複数スレッドを使える
#[tokio::main]
async fn main() {
    let results = tokio::join!(
        fetch("url1"),  // 並行して実行される
        fetch("url2"),
    );
}

// JavaScript: シングルスレッドのイベントループ
// async function main() {
//     const results = await Promise.all([
//         fetch("url1"),
//         fetch("url2"),
//     ]);
// }
```

### Rust と Python の非同期

```rust
// Rust: 真の並列実行が可能
#[tokio::main(flavor = "multi_thread")]
async fn main() {
    let handles: Vec<_> = urls
        .into_iter()
        .map(|url| tokio::spawn(fetch(url)))  // スレッドプール上で spawn される
        .collect();

    for handle in handles {
        let _ = handle.await;
    }
}

// Python: asyncio はシングルスレッド（CPU 処理には ProcessPoolExecutor を使う）
# async def main():
#     tasks = [asyncio.create_task(fetch(url)) for url in urls]
#     await asyncio.gather(*tasks)  # すべて同じスレッド上
```

---

## Send と Sync: Rust 固有の機能

コンパイル時のスレッド安全性マーカーを持つ主流言語は他にない。

| トレイト | 意味 | 自動実装 |
|-------|---------|-----------|
| `Send` | スレッド間で安全に移せる | ほとんどの型 |
| `Sync` | スレッド間で `&T` を安全に共有できる | スレッド安全な `&` を持つ型 |
| `!Send` | 1 つのスレッドに留まる必要がある | Rc, 生ポインタ |
| `!Sync` | 参照を共有できない | RefCell, Cell |

### なぜ重要か

```rust
// Rust はこれをコンパイル時に防ぐ:
use std::rc::Rc;

let rc = Rc::new(42);
std::thread::spawn(move || {
    println!("{}", rc);  // ERROR: Rc は Send ではない
});

// 他の言語では、これは実行時のバグになる:
// - Go: race detector が検出するかもしれない
// - Java: 未定義動作
// - Python: たいていは GIL に救われる
// - C++: 未定義動作
```

---

## 性能特性

| 観点 | Rust | Go | Java | C++ |
|--------|------|-----|------|-----|
| スレッドのオーバーヘッド | システムスレッドまたは M:N | M:N（goroutine） | システムまたは仮想 | システムスレッド |
| コンテキストスイッチ | OS レベルまたは協調的 | 軽い（goroutine） | OS レベル | OS レベル |
| メモリ | 予測可能（GC なし） | GC による停止 | GC による停止 | 予測可能 |
| 非同期のオーバーヘッド | ゼロコストの Future | ランタイムのオーバーヘッド | ボクシングのオーバーヘッド | 実装による |

### 使い分け

| シナリオ | 最適な選択 |
|----------|-------------|
| CPU バウンドの並列処理 | Rust（rayon）、C++ |
| I/O バウンドの並行処理 | Rust（tokio）、Go、Node.js |
| 低レイテンシが必要 | Rust, C++ |
| 迅速な開発 | Go, Python |
| 複雑な並行状態 | Rust（コンパイル時の安全性） |

---

## 発想の転換

### Go から

```
移行前: 「goroutine とチャネルを使えばいい」
移行後: 「何を、どのように共有できるかを明示的に宣言する」
```

要点:
- 暗黙の共有の代わりに `Arc<Mutex<T>>` を使う
- コンパイラがスレッド安全性を強制する
- 非同期には明示的なランタイムが必要

### Java から

```
移行前: 「とにかく synchronized を付けて、うまくいくよう祈る」
移行後: 「型がスレッド安全性を符号化し、コンパイラが強制する」
```

要点:
- synchronized キーワードは不要
- Mutex はデータを内包し、別個のものではない
- クリティカルセクションで GC による停止が起きない

### C++ から

```
移行前: 「注意し、ドキュメントを読み、サニタイザを使う」
移行後: 「コンパイラがデータ競合を検出する。型システムを信頼する」
```

要点:
- Send/Sync が慣習に取って代わる
- RAII のロックは任意ではなく必須
- 誤った並行コードを書くのがずっと難しくなる

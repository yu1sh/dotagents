# 並行性のよくあるエラーと修正

## E0277: スレッド間で Send できない

### エラーパターン
```rust
use std::rc::Rc;

let data = Rc::new(42);
std::thread::spawn(move || {
    println!("{}", data);  // エラー: Rc<i32> はスレッド間で送れない
});
```

### 修正方法

**方法 1: 代わりに Arc を使う**
```rust
use std::sync::Arc;

let data = Arc::new(42);
let data_clone = Arc::clone(&data);
std::thread::spawn(move || {
    println!("{}", data_clone);  // OK: Arc は Send
});
```

**方法 2: 所有しているデータをムーブする**
```rust
let data = 42;  // i32 は Copy かつ Send
std::thread::spawn(move || {
    println!("{}", data);  // OK
});
```

---

## E0277: スレッド間で共有できない（Sync でない）

### エラーパターン
```rust
use std::cell::RefCell;
use std::sync::Arc;

let data = Arc::new(RefCell::new(42));
// エラー: RefCell は Sync でない
```

### 修正方法

**方法 1: スレッド安全な内部可変性として Mutex を使う**
```rust
use std::sync::{Arc, Mutex};

let data = Arc::new(Mutex::new(42));
let data_clone = Arc::clone(&data);
std::thread::spawn(move || {
    let mut guard = data_clone.lock().unwrap();
    *guard += 1;
});
```

**方法 2: 読み取り中心のワークロードには RwLock を使う**
```rust
use std::sync::{Arc, RwLock};

let data = Arc::new(RwLock::new(42));
let data_clone = Arc::clone(&data);
std::thread::spawn(move || {
    let guard = data_clone.read().unwrap();
    println!("{}", *guard);
});
```

---

## デッドロックのパターン

### パターン 1: ロック順序によるデッドロック
```rust
// 危険: デッドロックの可能性あり
use std::sync::{Arc, Mutex};

let a = Arc::new(Mutex::new(1));
let b = Arc::new(Mutex::new(2));

// スレッド 1: a、b の順にロック
let a1 = Arc::clone(&a);
let b1 = Arc::clone(&b);
std::thread::spawn(move || {
    let _a = a1.lock().unwrap();
    let _b = b1.lock().unwrap();  // b を待つ
});

// スレッド 2: b、a の順にロック（逆順）
let a2 = Arc::clone(&a);
let b2 = Arc::clone(&b);
std::thread::spawn(move || {
    let _b = b2.lock().unwrap();
    let _a = a2.lock().unwrap();  // a を待つ -> デッドロック
});
```

### 修正: ロック順序を統一する
```rust
// 安全: 常に同じ順序（a の次に b）でロックする
std::thread::spawn(move || {
    let _a = a1.lock().unwrap();
    let _b = b1.lock().unwrap();
});

std::thread::spawn(move || {
    let _a = a2.lock().unwrap();  // 同じ順序
    let _b = b2.lock().unwrap();
});
```

### パターン 2: 自己デッドロック
```rust
// 危険: 同じ mutex を二重にロック
let m = Mutex::new(42);
let _g1 = m.lock().unwrap();
let _g2 = m.lock().unwrap();  // std::Mutex ではデッドロックする

// 修正: 必要なら parking_lot::ReentrantMutex を使う
// または、二重ロックを避けるようコードを組み直す
```

---

## await をまたぐ Mutex ガード

### エラーパターン
```rust
use std::sync::Mutex;
use tokio::time::sleep;

async fn bad_async() {
    let m = Mutex::new(42);
    let guard = m.lock().unwrap();
    sleep(Duration::from_secs(1)).await;  // 警告: ガードが await をまたいで保持される
    println!("{}", *guard);
}
```

### 修正方法

**方法 1: ロックのスコープを限定する**
```rust
async fn good_async() {
    let m = Mutex::new(42);
    let value = {
        let guard = m.lock().unwrap();
        *guard  // 値をコピー
    };  // ガードはここでドロップされる
    sleep(Duration::from_secs(1)).await;
    println!("{}", value);
}
```

**方法 2: tokio::sync::Mutex を使う**
```rust
use tokio::sync::Mutex;

async fn good_async() {
    let m = Mutex::new(42);
    let guard = m.lock().await;  // 非同期ロック
    sleep(Duration::from_secs(1)).await;  // tokio::Mutex なら OK
    println!("{}", *guard);
}
```

---

## データ競合の防止

### パターン: 同期の欠如
```rust
// これはコンパイルできない。Rust はデータ競合を防ぐ
use std::sync::Arc;

let data = Arc::new(0);
let d1 = Arc::clone(&data);
let d2 = Arc::clone(&data);

std::thread::spawn(move || {
    // *d1 += 1;  // エラー: Arc 越しには変更できない
});

std::thread::spawn(move || {
    // *d2 += 1;  // エラー: Arc 越しには変更できない
});
```

### 修正: 同期を追加する
```rust
use std::sync::{Arc, Mutex};
use std::sync::atomic::{AtomicI32, Ordering};

// 方法 1: Mutex
let data = Arc::new(Mutex::new(0));
let d1 = Arc::clone(&data);
std::thread::spawn(move || {
    *d1.lock().unwrap() += 1;
});

// 方法 2: アトミック（単純な型向け）
let data = Arc::new(AtomicI32::new(0));
let d1 = Arc::clone(&data);
std::thread::spawn(move || {
    d1.fetch_add(1, Ordering::SeqCst);
});
```

---

## チャネルのエラー

### 切断されたチャネル
```rust
use std::sync::mpsc;

let (tx, rx) = mpsc::channel();
drop(tx);  // 送信側をドロップ
match rx.recv() {
    Ok(v) => println!("{}", v),
    Err(_) => println!("channel disconnected"),  // こちらが実行される
}
```

### 修正: 切断を処理する
```rust
// ノンブロッキングには try_recv を使う
loop {
    match rx.try_recv() {
        Ok(msg) => handle(msg),
        Err(TryRecvError::Empty) => continue,
        Err(TryRecvError::Disconnected) => break,
    }
}

// またはイテレートする（切断時に停止する）
for msg in rx {
    handle(msg);
}
```

---

## 非同期のよくあるエラー

### spawn の忘れ
```rust
// 誤り: future がポーリングされない
async fn fetch_data() -> Result<Data, Error> { ... }

fn process() {
    fetch_data();  // 何も起きない。返された Future がドロップされる
}

// 正しい: await または spawn
async fn process() {
    let data = fetch_data().await;  // await した
}

fn process_sync() {
    tokio::spawn(fetch_data());  // spawn した
}
```

### 非同期コンテキストでのブロッキング
```rust
// 誤り: エグゼキュータをブロックする
async fn bad() {
    std::thread::sleep(Duration::from_secs(1));  // ブロックする
    std::fs::read_to_string("file.txt").unwrap();  // ブロックする
}

// 正しい: 非同期版を使う
async fn good() {
    tokio::time::sleep(Duration::from_secs(1)).await;
    tokio::fs::read_to_string("file.txt").await.unwrap();
}

// CPU バウンドな処理には spawn_blocking を使う
async fn compute() {
    let result = tokio::task::spawn_blocking(|| {
        heavy_computation()  // ここならブロックしてよい
    }).await.unwrap();
}
```

---

## スレッドのパニック処理

### 未処理のパニック
```rust
let handle = std::thread::spawn(|| {
    panic!("oops");
});

// メインスレッドは処理を続けるため、エラーを見逃すかもしれない
handle.join().unwrap();  // ここでパニックする
```

### 適切なエラー処理
```rust
let handle = std::thread::spawn(|| {
    panic!("oops");
});

match handle.join() {
    Ok(result) => println!("Success: {:?}", result),
    Err(e) => println!("Thread panicked: {:?}", e),
}

// 非同期の場合: catch_unwind を使う
use std::panic;

async fn safe_task() {
    let result = panic::catch_unwind(|| {
        risky_operation()
    });

    match result {
        Ok(v) => use_value(v),
        Err(_) => log_error("task panicked"),
    }
}
```

---
id: ptr-01
original_id: P.UNS.PTR.01
level: P
impact: CRITICAL
---

# 生ポインタをスレッド間で共有しない

## 概要

生ポインタ（`*const T`、`*mut T`）は、デフォルトでは `Send` でも `Sync` でもない。適切な同期を確保せずに、スレッド間で共有してはならない。

## 根拠

生ポインタには同期の保証がない。スレッド間で共有するとデータ競合につながりかねず、これは未定義動作である。

## 悪い例

```rust
use std::thread;

// DON'T: 生ポインタをスレッド間で共有する
fn bad_sharing() {
    let mut data = 42i32;
    let ptr = &mut data as *mut i32;

    let handle = thread::spawn(move || {
        // これは未定義動作である！
        unsafe { *ptr = 100; }
    });

    // メインスレッドも同時にアクセスしている - データ競合！
    unsafe { *ptr = 200; }

    handle.join().unwrap();
}

// DON'T: 構造体でラップして unsafe に Send を実装する
struct UnsafePtr(*mut i32);
unsafe impl Send for UnsafePtr {}  // 同期がなければ健全ではない！
```

## 良い例

```rust
use std::sync::{Arc, Mutex, atomic::{AtomicPtr, Ordering}};
use std::thread;

// DO: 共有された可変アクセスには Arc<Mutex<T>> を使う
fn good_mutex() {
    let data = Arc::new(Mutex::new(42i32));
    let data_clone = Arc::clone(&data);

    let handle = thread::spawn(move || {
        *data_clone.lock().unwrap() = 100;
    });

    *data.lock().unwrap() = 200;
    handle.join().unwrap();
}

// DO: ロックフリーなポインタ共有には AtomicPtr を使う
fn good_atomic() {
    let data = Box::into_raw(Box::new(42i32));
    let atomic_ptr = Arc::new(AtomicPtr::new(data));
    let atomic_clone = Arc::clone(&atomic_ptr);

    let handle = thread::spawn(move || {
        let ptr = atomic_clone.load(Ordering::Acquire);
        // SAFETY: アトミック操作を通じて排他的にアクセスしている
        unsafe { println!("Value: {}", *ptr); }
    });

    handle.join().unwrap();

    // SAFETY: すべてのスレッドが終了しており、このメモリは自分が所有している
    unsafe { drop(Box::from_raw(atomic_ptr.load(Ordering::Relaxed))); }
}

// DO: どうしても生ポインタを使う場合は、排他的アクセスを確保する
fn good_exclusive() {
    let mut data = vec![1, 2, 3];

    // ポインタではなく、データの所有権をスレッドに渡す
    let handle = thread::spawn(move || {
        data.push(4);
        data
    });

    let data = handle.join().unwrap();
    println!("{:?}", data);
}
```

## 生ポインタをスレッド間で使ってよい場合

適切な同期がある場合に限る。
- 適切なメモリオーダリングを指定した `AtomicPtr` を使う
- `Mutex` で保護する（ポインタではなく Mutex を共有する）
- メモリオーダリングを慎重に扱うロックフリーのアルゴリズムを使う

## チェックリスト

- [ ] ポインタがスレッドの境界を越えていないか？
- [ ] 並行アクセスを防ぐ同期があるか？
- [ ] より高レベルの抽象化（Arc、Mutex）を使えないか？
- [ ] Send/Sync を実装する場合、スレッド安全性は証明されているか？

## 関連ルール

- `safety-05`: Send/Sync を実装するときは安全性を考慮する
- `safety-02`: 安全性の不変条件を検証する

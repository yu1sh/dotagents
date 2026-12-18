---
id: safety-05
original_id: P.UNS.SAS.05
level: P
impact: CRITICAL
clippy: non_send_fields_in_send_ty
---

# 自動トレイトを手動で実装するときは安全性を考慮する

## 概要

`Send` や `Sync` を手動で実装するときは、スレッド安全性の不変条件が守られることを確認しなければならない。

## 根拠

`Send` と `Sync` は unsafe なトレイトである。誤った実装はデータ競合を引き起こし、それは未定義動作（UB）だからだ。コンパイラは保守的に自動実装するが、手動で実装する場合は慎重な分析が必要になる。

## トレイトの意味

- **`Send`**: 所有権を別のスレッドへ安全に移せる
- **`Sync`**: 参照（`&T`）をスレッド間で安全に共有できる（つまり `&T: Send`）

## 悪い例

```rust
// DON'T: スレッド安全性のない unsafe な Send/Sync
struct NotThreadSafe {
    ptr: *mut i32,  // 生ポインタは Send/Sync ではない
}

// BAD: これは健全ではない！
unsafe impl Send for NotThreadSafe {}
unsafe impl Sync for NotThreadSafe {}

// DON'T: unsafe な Sync を持つ Rc 風の型
struct MyRc<T> {
    ptr: *mut RcInner<T>,
}

struct RcInner<T> {
    count: usize,  // アトミックではない！
    data: T,
}

// BAD: count がアトミックではなく、並行アクセスは UB
unsafe impl<T: Send> Sync for MyRc<T> {}
```

## 良い例

```rust
use std::sync::atomic::{AtomicUsize, Ordering};
use std::ptr::NonNull;

// DO: スレッド安全な参照カウントにアトミック操作を使う
struct MyArc<T> {
    ptr: NonNull<ArcInner<T>>,
}

struct ArcInner<T> {
    count: AtomicUsize,  // スレッド安全性のためアトミック
    data: T,
}

// SAFETY: データはアトミックな参照カウントの背後にあり、
// T: Send + Sync によりデータ自体もスレッド安全である
unsafe impl<T: Send + Sync> Send for MyArc<T> {}
unsafe impl<T: Send + Sync> Sync for MyArc<T> {}

// DO: なぜ安全なのかを文書化する
/// 生のファイルディスクリプタをスレッド安全にラップする型。
///
/// # Safety
///
/// ファイルディスクリプタはこの構造体の生存期間中は有効であり、
/// ファイルディスクリプタはどのスレッドから使っても安全である。
struct ThreadSafeFd {
    fd: std::os::unix::io::RawFd,
}

// SAFETY: ファイルディスクリプタは単なる整数であり、
// どのスレッドからでも使える。実際の I/O 操作は
// OS レベルでスレッド安全である。
unsafe impl Send for ThreadSafeFd {}
unsafe impl Sync for ThreadSafeFd {}
```

## 判断ツリー

```
型が次を含むか:
  - 生ポインタ？ → おそらく自動では Send/Sync にならない
  - Rc/RefCell？ → Sync ではない（Rc は Send でもない）
  - Cell/UnsafeCell？ → Sync ではない
  - 内部可変性？ → Sync にするには同期が必要

手動で実装する場合:
  - Send: 別のスレッドがこれを安全に drop できるか？
  - Sync: 複数のスレッドが &self メソッドを安全に呼び出せるか？
```

## チェックリスト

- [ ] 型に Send/Sync ではないフィールドが含まれていないか？
- [ ] 内部可変性が適切に同期されているか（Mutex、アトミック）？
- [ ] 並行アクセスでデータ競合が起きないか？
- [ ] 実装が安全である理由を文書化したか？

## 関連ルール

- `ptr-01`: 生ポインタをスレッド間で共有しない
- `safety-02`: 安全性の不変条件を検証する

---
id: safety-08
original_id: P.UNS.SAS.08
level: P
impact: CRITICAL
clippy: mut_from_ref
---

# 不変引数から可変の戻り値を返すのは誤り

## 概要

`&self` や `&T` を取る関数は、内部可変性なしに、同じデータへの `&mut T` を返してはならない。

## 根拠

`&` から `&mut` を返すと、Rust のエイリアスの規則に違反する。呼び出し側は不変借用を持つため、追加の `&` 参照を作れる。`&mut` を返すと可変なエイリアスが生じ、未定義動作（UB）になる。

## 悪い例

```rust
// DON'T: &self から &mut を返す
struct Container {
    data: i32,
}

impl Container {
    // WRONG: これは未定義動作！
    pub fn get_mut(&self) -> &mut i32 {
        unsafe {
            // & から &mut を作るのは常に誤り
            &mut *(&self.data as *const i32 as *mut i32)
        }
    }
}

// DON'T: & を &mut に transmute する
fn bad_transmute<T>(reference: &T) -> &mut T {
    unsafe { std::mem::transmute(reference) }  // UB!
}
```

## 良い例

```rust
use std::cell::{Cell, RefCell, UnsafeCell};

// DO: 内部可変性の型を使う
struct Container {
    data: Cell<i32>,          // Copy 型向け
    complex: RefCell<String>, // 実行時検査付きで、Copy でない型向け
}

impl Container {
    pub fn get(&self) -> i32 {
        self.data.get()
    }

    pub fn set(&self, value: i32) {
        self.data.set(value);
    }

    pub fn modify_complex(&self, f: impl FnOnce(&mut String)) {
        f(&mut self.complex.borrow_mut());
    }
}

// DO: 独自の内部可変性には UnsafeCell を使う
struct MyMutex<T> {
    locked: std::sync::atomic::AtomicBool,
    data: UnsafeCell<T>,
}

impl<T> MyMutex<T> {
    pub fn lock(&self) -> MutexGuard<'_, T> {
        // ロックを取得する...
        MutexGuard { mutex: self }
    }
}

struct MutexGuard<'a, T> {
    mutex: &'a MyMutex<T>,
}

impl<T> std::ops::DerefMut for MutexGuard<'_, T> {
    fn deref_mut(&mut self) -> &mut T {
        // SAFETY: ロックを保持しているため、排他的アクセスが保証される
        unsafe { &mut *self.mutex.data.get() }
    }
}
```

## 唯一の正当なパターン

`&` から `&mut` を得る唯一の方法は `UnsafeCell` を通すことである。

```rust
use std::cell::UnsafeCell;

struct ValidInteriorMut {
    data: UnsafeCell<i32>,
}

impl ValidInteriorMut {
    // これが健全なのは、UnsafeCell がエイリアスの規則の対象外であり、
    // かつ（ロックなどで）排他的アクセスを保証している場合に限る
    pub fn get_mut(&self) -> &mut i32 {
        // 他の参照が存在しないことを必ず保証すること！
        unsafe { &mut *self.data.get() }
    }
}
```

## チェックリスト

- [ ] `&` を取るメソッドから &mut を返そうとしていないか？
- [ ] そうなら、UnsafeCell またはそれを基にした型を使っているか？
- [ ] &mut を作る前に排他的アクセスを保証しているか？
- [ ] Cell、RefCell、Mutex で安全に解決できないか？

## 関連ルール

- `ptr-05`: *const を *mut に手動で変換しない
- `safety-02`: 安全性の不変条件を検証する

---
id: ptr-05
original_id: G.UNS.PTR.02
level: G
impact: CRITICAL
clippy: cast_ref_to_mut
---

# 不変ポインタを手動で可変ポインタに変換しない

## 概要

`*const T` を `*mut T` にキャストし、デリファレンスして書き込んではならない。エイリアスの規則に違反し、未定義動作（UB）になる。

## 根拠

`&T` から作った `*const T` は不変であることを意味する。他の参照が存在しうる。`*const T` から作った `*mut T` を通して書き込むと可変なエイリアスが生じ、UB になる。

## 悪い例

```rust
// DON'T: *const を *mut にキャストする
fn bad_mutate(value: &i32) {
    let ptr = value as *const i32 as *mut i32;
    unsafe { *ptr = 42; }  // UB: & を通して変更している
}

// DON'T: transmute で変換する
fn bad_transmute(value: &i32) -> &mut i32 {
    unsafe { std::mem::transmute(value) }  // UB!
}

// DON'T: 「これが唯一の参照だと分かっている」
fn bad_claim(value: &i32) {
    // 唯一の参照だと「分かっている」場合でも、
    // コンパイラは & を変更なしと仮定する
    let ptr = value as *const i32 as *mut i32;
    unsafe { *ptr += 1; }  // やはり UB - コンパイラが誤った最適化をしうる
}
```

## 良い例

```rust
// DO: 変更が必要なら &mut を受け取る
fn good_mutate(value: &mut i32) {
    *value = 42;
}

// DO: 内部可変性を使う
use std::cell::{Cell, RefCell, UnsafeCell};

struct Mutable {
    value: Cell<i32>,  // 内部可変性
}

impl Mutable {
    fn modify(&self) {
        self.value.set(42);  // OK: Cell が内部可変性を提供する
    }
}

// DO: 生の unsafe な内部可変性が必要なら UnsafeCell を使う
struct RawMutable {
    value: UnsafeCell<i32>,
}

impl RawMutable {
    fn modify(&self) {
        // SAFETY: 排他的アクセスは外部の手段で保証している
        unsafe { *self.value.get() = 42; }
    }
}
```

## UnsafeCell という例外

`&self` から `*mut T` を得る唯一の正当な方法は `UnsafeCell<T>` である。

```rust
use std::cell::UnsafeCell;

pub struct MyMutex<T> {
    data: UnsafeCell<T>,
    // ... ロックの状態
}

impl<T> MyMutex<T> {
    pub fn lock(&self) -> Guard<'_, T> {
        // ロックを取得する...

        // SAFETY: UnsafeCell が許可しており、ロックが排他性を保証する
        Guard { data: unsafe { &mut *self.data.get() } }
    }
}
```

## なぜ常に UB なのか

コンパイラは次を仮定する。
1. `&T` は変更が起きないことを意味する
2. 複数の `&T` が同時に存在しうる
3. これらの仮定に基づいて最適化を行える

キャストしたポインタ経由で変更すると、次が起きる。
1. 他の `&T` 参照が不整合な値を見る
2. コンパイラが読み取りをキャッシュまたは除去しうる
3. 結果が予測できなくなる

## チェックリスト

- [ ] `&` を通して変更しようとしていないか？
- [ ] 代わりに `&mut` を使うべきではないか？
- [ ] `Cell`、`RefCell`、`UnsafeCell` を使うべきではないか？
- [ ] 元の型は内部可変性を想定して設計されているか？

## 関連ルール

- `safety-08`: 不変引数から可変の戻り値を作るのは誤り
- `safety-02`: 安全性の不変条件を検証する

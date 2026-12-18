---
id: safety-06
original_id: P.UNS.SAS.06
level: P
impact: HIGH
---

# 公開 API で生ポインタを公開しない

## 概要

公開 API では、生ポインタを公開せず、安全な抽象化（参照、スライス、スマートポインタ）を使う。

## 根拠

生ポインタは Rust の安全性の保証を迂回する。公開 API で公開すると、利用者を unsafe コードに追い込み、未定義動作（UB）を容易に生んでしまう。

## 悪い例

```rust
// DON'T: 公開 API で生ポインタを公開する
pub struct Buffer {
    data: *mut u8,
    len: usize,
}

impl Buffer {
    // BAD: 生ポインタを返す
    pub fn as_ptr(&self) -> *const u8 {
        self.data
    }

    // BAD: 生ポインタを入力に取る
    pub fn from_ptr(ptr: *mut u8, len: usize) -> Self {
        Self { data: ptr, len }
    }

    // BAD: 内部ポインタを可変のまま公開する
    pub fn as_mut_ptr(&mut self) -> *mut u8 {
        self.data
    }
}
```

## 良い例

```rust
// DO: 安全な抽象化を使う
pub struct Buffer {
    data: Vec<u8>,
}

impl Buffer {
    // 安全な参照を返す
    pub fn as_slice(&self) -> &[u8] {
        &self.data
    }

    // 安全な入力を取る
    pub fn from_slice(data: &[u8]) -> Self {
        Self { data: data.to_vec() }
    }

    // 安全な参照を通した可変アクセス
    pub fn as_mut_slice(&mut self) -> &mut [u8] {
        &mut self.data
    }
}

// DO: 生ポインタが必要なら、ドキュメント付きの unsafe API として提供する
impl Buffer {
    /// バッファのデータへのポインタを返す。
    ///
    /// # Safety
    ///
    /// このポインタは `self.len()` バイトの範囲で有効であり、
    /// Buffer が drop または再割り当てされた後は使ってはならない。
    pub fn as_ptr(&self) -> *const u8 {
        self.data.as_ptr()
    }

    /// 生ポインタから Buffer を作成する。
    ///
    /// # Safety
    ///
    /// - `ptr` は `len` バイトの有効なデータを指していなければならない
    /// - メモリはグローバルアロケータで確保されていなければならない
    /// - 呼び出し側は、メモリの所有権を Buffer に移す
    pub unsafe fn from_raw_parts(ptr: *mut u8, len: usize, cap: usize) -> Self {
        Self {
            data: Vec::from_raw_parts(ptr, len, cap)
        }
    }
}
```

## 安全なポインタ API のパターン

```rust
// パターン 1: 内部ポインタには NonNull を使う
use std::ptr::NonNull;

pub struct MyBox<T> {
    ptr: NonNull<T>,  // 内部でのみ使う
}

impl<T> MyBox<T> {
    // 安全な公開 API
    pub fn get(&self) -> &T {
        // SAFETY: MyBox が存在する間、ptr は常に有効
        unsafe { self.ptr.as_ref() }
    }
}

// パターン 2: コールバック方式のアクセス
impl Buffer {
    // 利用者は制御された範囲内でポインタを扱える
    pub fn with_ptr<F, R>(&self, f: F) -> R
    where
        F: FnOnce(*const u8, usize) -> R,
    {
        f(self.data.as_ptr(), self.data.len())
    }
}
```

## チェックリスト

- [ ] この API はポインタの代わりに参照を使えないか？
- [ ] この API はポインタと長さの代わりにスライスを使えないか？
- [ ] ポインタが必要な場合、API に `unsafe` を付けているか？
- [ ] 安全性の要件を文書化しているか？

## 関連ルール

- `general-03`: unsafe な項目にエイリアスを作らない
- `safety-10`: 公開 unsafe 関数には安全性の要件を文書化する

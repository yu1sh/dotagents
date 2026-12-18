---
id: safety-03
original_id: P.UNS.SAS.03
level: P
impact: CRITICAL
clippy: uninit_assumed_init
---

# 公開 API で未初期化メモリを公開しない

## 概要

公開 API は、未初期化メモリを呼び出し側へ返したり公開したりしてはならない。

## 根拠

未初期化メモリの読み取りは、Rust では未定義動作（UB）である。安全なコードが、API を通して未初期化メモリにアクセスできてはならない。

## 悪い例

```rust
// DON'T: 未初期化メモリを公開する
pub struct Buffer {
    data: [u8; 1024],
    len: usize,
}

impl Buffer {
    pub fn new() -> Self {
        // BAD: data が未初期化
        unsafe {
            Self {
                data: std::mem::MaybeUninit::uninit().assume_init(),
                len: 0,
            }
        }
    }

    // BAD: 未初期化の可能性があるデータへの参照を返している
    pub fn as_slice(&self) -> &[u8] {
        &self.data[..self.len]  // len が初期化済みの範囲を超えていたら？
    }
}
```

## 良い例

```rust
use std::mem::MaybeUninit;

// DO: MaybeUninit を正しく使い、初期化済みのデータだけを公開する
pub struct Buffer {
    data: Box<[MaybeUninit<u8>; 1024]>,
    len: usize,  // 不変条件: data[0..len] は初期化済み
}

impl Buffer {
    pub fn new() -> Self {
        Self {
            // MaybeUninit は初期化を必要としない
            data: Box::new([MaybeUninit::uninit(); 1024]),
            len: 0,
        }
    }

    pub fn push(&mut self, byte: u8) {
        if self.len < 1024 {
            self.data[self.len].write(byte);
            self.len += 1;
        }
    }

    // 初期化済みの部分だけを返す
    pub fn as_slice(&self) -> &[u8] {
        // SAFETY: self.len バイトは初期化済み（不変条件）
        unsafe {
            std::slice::from_raw_parts(
                self.data.as_ptr() as *const u8,
                self.len
            )
        }
    }
}

impl Drop for Buffer {
    fn drop(&mut self) {
        // 初期化済みの要素だけを drop する
        // u8 では何もしないが、Drop を持つ型では重要になる
    }
}
```

## 未初期化メモリのパターン

```rust
// パターン 1: 初期化を遅らせるための MaybeUninit
let mut value: MaybeUninit<ExpensiveType> = MaybeUninit::uninit();
initialize_expensive(&mut value);
let value = unsafe { value.assume_init() };

// パターン 2: 拡張可能なバッファには Vec::with_capacity
let mut vec = Vec::with_capacity(100);
// vec.len() は 0、容量は 100
// 未初期化メモリにはアクセスできない

// パターン 3: Box::new_uninit（nightly）
let mut boxed = Box::<[u8; 1024]>::new_uninit();
boxed.write([0u8; 1024]);
let boxed = unsafe { boxed.assume_init() };
```

## チェックリスト

- [ ] API が未初期化メモリへの参照を返すことはないか？
- [ ] 長さ・容量の不変条件が正しく保たれているか？
- [ ] 未初期化データに transmute ではなく MaybeUninit を使っているか？

## 関連ルール

- `mem-06`: 未初期化メモリには MaybeUninit<T> を使う
- `safety-01`: 部分的な初期化に対するパニック安全性

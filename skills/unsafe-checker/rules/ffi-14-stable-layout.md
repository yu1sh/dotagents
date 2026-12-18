---
id: ffi-14
original_id: P.UNS.FFI.14
level: P
impact: HIGH
---

# FFI で使う型は安定したレイアウトを持つべきである

## 概要

FFI の型は、バージョン間でレイアウトが変わってはならない。`#[repr(C)]` を使い、ジェネリックな `std` の型のようにレイアウトが不安定な型は避ける。

## 根拠

- ABI 互換性には安定したレイアウトが必要である
- 動的ライブラリは、異なるコンパイラバージョンでビルドされたものがロードされることがある
- レイアウトが変わるとバイナリ互換性が壊れる

## 悪い例

```rust
// DON'T: レイアウトが不安定な Rust の std の型を FFI で使う
extern "C" {
    // Vec のレイアウトは安定していない！
    fn bad_vec(v: Vec<i32>);

    // String のレイアウトは安定していない！
    fn bad_string(s: String);

    // HashMap のレイアウトはバージョン間で異なる
    fn bad_map(m: std::collections::HashMap<i32, i32>);
}

// DON'T: Rust 固有の型を C の構造体で使う
#[repr(C)]
struct BadMixed {
    id: i32,
    data: Vec<u8>,  // Vec は C 互換ではない！
}

// DON'T: ヌル値最適化を前提に Option を使う
#[repr(C)]
struct BadOption {
    value: Option<std::num::NonZeroU32>,  // レイアウトが変わるかもしれない！
}
```

## 良い例

```rust
use std::os::raw::{c_int, c_char, c_void};

// DO: C 互換の型を使う
#[repr(C)]
struct GoodStruct {
    id: c_int,
    name: *const c_char,  // C 形式の文字列
    data: *const c_void,  // 汎用ポインタ
    data_len: usize,
}

// DO: Vec が提供するものを明示的な構造体で表す
#[repr(C)]
struct GoodBuffer {
    ptr: *mut u8,
    len: usize,
    cap: usize,
}

impl GoodBuffer {
    fn from_vec(mut v: Vec<u8>) -> Self {
        let buf = Self {
            ptr: v.as_mut_ptr(),
            len: v.len(),
            cap: v.capacity(),
        };
        std::mem::forget(v);
        buf
    }

    /// # Safety
    /// from_vec() で作られたものでなければならない
    unsafe fn into_vec(self) -> Vec<u8> {
        Vec::from_raw_parts(self.ptr, self.len, self.cap)
    }
}

// DO: 上限のあるデータには固定長配列を使う
#[repr(C)]
struct FixedName {
    name: [c_char; 64],
    name_len: usize,
}

// DO: 安定した独自の option 型を定義する
#[repr(C)]
struct OptionalU32 {
    has_value: bool,
    value: u32,
}

impl From<Option<u32>> for OptionalU32 {
    fn from(opt: Option<u32>) -> Self {
        match opt {
            Some(v) => Self { has_value: true, value: v },
            None => Self { has_value: false, value: 0 },
        }
    }
}
```

## FFI 向けの安定した型

| 代わりに避ける型 | 安定した型 |
|----------------|-------------|
| `Vec<T>` | `*mut T` + `len` + `cap` |
| `String` | `*const c_char` または `*mut c_char` + `len` |
| `&[T]` | `*const T` + `len` |
| `Option<T>` | 独自のタグ付き構造体 |
| `Result<T, E>` | エラーコード + 出力パラメータ |
| `Box<T>` | `*mut T` |
| `bool` | `c_int` または明示的な `u8` |

## チェックリスト

- [ ] C 互換のプリミティブ型だけを使っているか？
- [ ] FFI シグネチャで std のコレクション型を避けているか？
- [ ] Rust の型に対して安定したラッパーを作ったか？
- [ ] 他言語向けにレイアウトを文書化しているか？

## 関連ルール

- `ffi-13`: データレイアウトの一貫性を保つ
- `ffi-05`: ポータブルな型エイリアスを使う

---
id: ffi-05
original_id: P.UNS.FFI.05
level: P
impact: HIGH
---

# std または libc の移植可能な型エイリアスを使う

## 概要

C 互換の型には、`std::os::raw` または `libc` crate の型エイリアスを使う。C の型のサイズを仮定してはならない。

## 根拠

- C の型のサイズはプラットフォームによって異なる（`int` が常に 32 ビットとは限らない）
- `long` は Windows では 32 ビット、Unix では 64 ビットである
- Rust のプリミティブ型を直接使うと、移植性のバグを招く

## 悪い例

```rust
// DON'T: C との相互運用に Rust の型を直接使う
extern "C" {
    fn c_function(x: i32, y: i64) -> i32;  // C の型と一致しない可能性がある！
}

// DON'T: サイズを仮定する
#[repr(C)]
struct BadStruct {
    count: i32,   // C の 'int' は 32 ビットとは限らない
    size: i64,    // C の 'long' はプラットフォームによって異なる！
    ptr: usize,   // size_t？ intptr_t？ 別物である！
}
```

## 良い例

```rust
use std::os::raw::{c_int, c_long, c_char, c_void};

// DO: std::os::raw の型を使う
extern "C" {
    fn c_function(x: c_int, y: c_long) -> c_int;
}

// DO: より多くの型には libc を使う
use libc::{size_t, ssize_t, off_t, pid_t, time_t};

extern "C" {
    fn read(fd: c_int, buf: *mut c_void, count: size_t) -> ssize_t;
    fn lseek(fd: c_int, offset: off_t, whence: c_int) -> off_t;
    fn getpid() -> pid_t;
}

// DO: C 構造体のレイアウトに合わせる
#[repr(C)]
struct GoodStruct {
    count: c_int,
    size: c_long,
    data: *mut c_void,
}

// DO: ポインタサイズの整数には isize/usize を使う
#[repr(C)]
struct PointerSized {
    offset: isize,     // intptr_t に相当
    size: usize,       // ポインタ演算での size_t
}
```

## 型対応表

| C の型 | Rust の型 | 備考 |
|--------|-----------|-------|
| `char` | `c_char` | 符号付きの場合も符号なしの場合もある！ |
| `signed char` | `i8` | |
| `unsigned char` | `u8` | |
| `short` | `c_short` | 通常は i16 |
| `int` | `c_int` | 通常は i32 |
| `long` | `c_long` | 32 ビットまたは 64 ビット！ |
| `long long` | `c_longlong` | 通常は i64 |
| `size_t` | `usize` または `libc::size_t` | |
| `ssize_t` | `isize` または `libc::ssize_t` | |
| `float` | `c_float` / `f32` | |
| `double` | `c_double` / `f64` | |
| `void*` | `*mut c_void` | |
| `const void*` | `*const c_void` | |

## プラットフォームごとの違い

```rust
#[cfg(target_pointer_width = "64")]
type PtrDiff = i64;

#[cfg(target_pointer_width = "32")]
type PtrDiff = i32;

// より良い方法: isize を使う
let diff: isize = ptr1 as isize - ptr2 as isize;
```

## チェックリスト

- [ ] FFI に std::os::raw または libc の型を使っているか
- [ ] c_long が 64 ビットだと仮定していないか
- [ ] サイズには size_t/usize を使っているか
- [ ] 複数のプラットフォームでテストしたか

## 関連ルール

- `ffi-13`: データレイアウトの一貫性を確保する
- `ffi-14`: FFI で使う型は安定したレイアウトを持たせる

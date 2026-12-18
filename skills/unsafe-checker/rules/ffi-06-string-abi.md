---
id: ffi-06
original_id: P.UNS.FFI.06
level: P
impact: HIGH
---

# Rust と C の間で文字列の C ABI 互換性を確保する

## 概要

FFI をまたいで文字列を渡すときは、エンコーディング、ヌル終端、メモリの所有権について双方の認識を一致させる。

## 根拠

- Rust の文字列は UTF-8 であり、C の文字列はバイト配列である
- C はヌル終端を期待するが、Rust の文字列にはそれがない
- リークや二重解放を避けるため、メモリの所有権を明示しなければならない

## 文字列の受け渡しパターン

### Rust から C へ（呼び出し側が確保）

```rust
use std::ffi::CString;
use std::os::raw::c_char;

extern "C" {
    fn c_process_string(s: *const c_char);
}

fn rust_to_c(s: &str) -> Result<(), std::ffi::NulError> {
    let c_string = CString::new(s)?;
    // c_string はスコープの終わりまで生きる
    unsafe {
        c_process_string(c_string.as_ptr());
    }
    // c_string はここで drop され、メモリが解放される
    Ok(())
}
```

### C から Rust へ（C が確保し、Rust は借用）

```rust
use std::ffi::CStr;
use std::os::raw::c_char;

extern "C" {
    fn c_get_string() -> *const c_char;
}

fn c_to_rust() -> Option<String> {
    let ptr = unsafe { c_get_string() };
    if ptr.is_null() {
        return None;
    }
    // C から借用するだけで、所有権は取らない
    let c_str = unsafe { CStr::from_ptr(ptr) };
    Some(c_str.to_string_lossy().into_owned())
}
```

### C から Rust へ（所有権の移譲）

```rust
extern "C" {
    fn c_create_string() -> *mut c_char;
    fn c_free_string(s: *mut c_char);
}

struct CAllocatedString {
    ptr: *mut c_char,
}

impl CAllocatedString {
    fn new() -> Option<Self> {
        let ptr = unsafe { c_create_string() };
        if ptr.is_null() {
            None
        } else {
            Some(Self { ptr })
        }
    }

    fn as_str(&self) -> &str {
        let c_str = unsafe { CStr::from_ptr(self.ptr) };
        c_str.to_str().unwrap_or("")
    }
}

impl Drop for CAllocatedString {
    fn drop(&mut self) {
        unsafe { c_free_string(self.ptr); }
    }
}
```

### Rust から C へ（所有権の移譲）

```rust
extern "C" {
    fn c_take_ownership(s: *mut c_char);  // C が解放する
}

fn give_to_c(s: &str) -> Result<(), std::ffi::NulError> {
    let c_string = CString::new(s)?;
    let ptr = c_string.into_raw();  // CString を drop しない

    unsafe {
        c_take_ownership(ptr);
        // このメモリは C が所有する
        // Rust 側で解放するには: let _ = CString::from_raw(ptr);
    }
    Ok(())
}
```

## エンコーディングに関する考慮事項

```rust
// UTF-8 からプラットフォームのエンコーディングへ
use std::ffi::OsString;
use std::os::unix::ffi::OsStrExt;

fn to_platform_string(s: &str) -> CString {
    // Unix では通常 UTF-8 でそのまま動く
    CString::new(s).unwrap()
}

#[cfg(windows)]
fn to_wide_string(s: &str) -> Vec<u16> {
    use std::os::windows::ffi::OsStrExt;
    std::ffi::OsStr::new(s)
        .encode_wide()
        .chain(std::iter::once(0))
        .collect()
}
```

## チェックリスト

- [ ] C に渡す文字列はヌル終端されているか
- [ ] 誰がメモリを確保し、誰が解放するか
- [ ] エンコーディング（UTF-8、ASCII、プラットフォーム依存）は文書化されているか
- [ ] 変換エラー（途中のヌル、不正な UTF-8）を処理しているか

## 関連ルール

- `ffi-01`: FFI 境界では CString/CStr を使う
- `ffi-02`: std::ffi のドキュメントを読む

---
id: ffi-01
original_id: P.UNS.FFI.01
level: P
impact: HIGH
---

# 公開 Rust API から C へ文字列を直接渡さない

## 概要

FFI 境界での文字列の扱いには `CString` と `CStr` を使う。Rust の `String` や `&str` を C に直接渡してはならない。

## 根拠

- Rust の文字列は UTF-8 であり、ヌル終端されていない
- C の文字列にはヌル終端が必要
- Rust の文字列は途中にヌルバイトを含みうる
- Rust の String と C の char* ではメモリレイアウトが異なる

## 悪い例

```rust
extern "C" {
    fn c_print(s: *const u8);
    fn c_strlen(s: *const u8) -> usize;
}

// DON'T: Rust の文字列を直接渡す
fn bad_print(s: &str) {
    unsafe {
        c_print(s.as_ptr());  // ヌル終端されていない！
    }
}

// DON'T: 長さが一致すると仮定する
fn bad_strlen(s: &str) -> usize {
    unsafe {
        c_strlen(s.as_ptr())  // バッファの終端を越えて読む可能性がある
    }
}

// DON'T: FFI のシグネチャに String を使う
extern "C" fn bad_callback(s: String) {  // 誤り！
    println!("{}", s);
}
```

## 良い例

```rust
use std::ffi::{CString, CStr};
use std::os::raw::c_char;

extern "C" {
    fn c_print(s: *const c_char);
    fn c_strlen(s: *const c_char) -> usize;
    fn c_get_string() -> *const c_char;
}

// DO: C に渡すために CString に変換する
fn good_print(s: &str) -> Result<(), std::ffi::NulError> {
    let c_string = CString::new(s)?;  // ヌル終端を追加し、途中のヌルを検査する
    unsafe {
        c_print(c_string.as_ptr());
    }
    Ok(())
}

// DO: C の文字列を受け取るときは CStr を使う
fn good_receive() -> String {
    unsafe {
        let ptr = c_get_string();
        let c_str = CStr::from_ptr(ptr);
        c_str.to_string_lossy().into_owned()
    }
}

// DO: 途中のヌルバイトを処理する
fn handle_nulls(s: &str) {
    match CString::new(s) {
        Ok(c_string) => unsafe { c_print(c_string.as_ptr()) },
        Err(e) => {
            // 文字列の e.nul_position() の位置に途中のヌルがある
            eprintln!("String contains null byte at {}", e.nul_position());
        }
    }
}

// DO: コールバックでは適切な型を使う
extern "C" fn good_callback(s: *const c_char) {
    if !s.is_null() {
        let c_str = unsafe { CStr::from_ptr(s) };
        if let Ok(rust_str) = c_str.to_str() {
            println!("{}", rust_str);
        }
    }
}
```

## 文字列型の比較

| 型 | ヌル終端 | エンコーディング | 用途 |
|------|-----------------|----------|-----|
| `String` | なし | UTF-8 | Rust の所有型 |
| `&str` | なし | UTF-8 | Rust の借用型 |
| `CString` | あり | バイト | Rust から C へ渡す所有型 |
| `&CStr` | あり | バイト | Rust から C へ渡す借用型 |
| `*const c_char` | あり | バイト | FFI ポインタ |
| `OsString` | プラットフォーム依存 | プラットフォーム依存 | パス、環境変数 |

## チェックリスト

- [ ] Rust の文字列を C に渡していないか → CString を使う
- [ ] C の文字列を受け取っていないか → CStr を使う
- [ ] 文字列にヌルバイトが含まれないか → NulError を処理する
- [ ] C から返るヌルポインタを確認しているか

## 関連ルール

- `ffi-02`: std::ffi の型のドキュメントを読む
- `ffi-06`: C ABI の文字列互換性を確保する

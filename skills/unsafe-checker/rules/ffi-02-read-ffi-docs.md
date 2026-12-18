---
id: ffi-02
original_id: P.UNS.FFI.02
level: P
impact: MEDIUM
---

# std::ffi の型を使うときはドキュメントを注意深く読む

## 概要

`std::ffi` モジュールには、微妙な違いのある型が多数ある。誤用を避けるため、ドキュメントを注意深く読む。

## std::ffi の主要な型

### CString と CStr

```rust
use std::ffi::{CString, CStr};
use std::os::raw::c_char;

// CString: 所有型、ヒープ確保、ヌル終端
// - C に渡す文字列を作るときに使う
// - メモリを所有する
let owned = CString::new("hello").unwrap();
let ptr: *const c_char = owned.as_ptr();
// ptr は `owned` が drop されるまで有効

// CStr: 借用型、ヌル終端
// - C から文字列を受け取るときに使う
// - メモリを所有しない
let borrowed: &CStr = unsafe { CStr::from_ptr(ptr) };
// borrowed は ptr が有効な間は有効
```

### OsString と OsStr

```rust
use std::ffi::{OsString, OsStr};
use std::path::Path;

// OsString/OsStr: プラットフォームネイティブの文字列
// - Windows: 不正な形式の UTF-16 の可能性がある
// - Unix: 任意のバイト列
// - パスや環境変数に使う

let path = Path::new("/some/path");
let os_str: &OsStr = path.as_os_str();

// Rust の文字列に変換する（失敗することがある）
if let Some(s) = os_str.to_str() {
    println!("Valid UTF-8: {}", s);
}
```

### c_void と不透明型

```rust
use std::ffi::c_void;

extern "C" {
    fn get_handle() -> *mut c_void;
    fn use_handle(h: *mut c_void);
}

// c_void は本当に不透明なポインタ用
// より良い方法: 専用の不透明型を使う（ffi-17 を参照）
```

## よくある落とし穴

```rust
use std::ffi::CString;

// 落とし穴 1: CString::as_ptr() のライフタイム
fn bad_ptr() -> *const i8 {
    let s = CString::new("hello").unwrap();
    s.as_ptr()  // dangling！ s は関数の終わりで drop される
}

fn good_ptr(s: &CString) -> *const i8 {
    s.as_ptr()  // OK: s はポインタより長く生きる
}

// 落とし穴 2: 途中にヌルを含む CString::new
let result = CString::new("hello\0world");
assert!(result.is_err());  // 途中にヌルがある！

// 落とし穴 3: CStr::from_ptr の安全性
unsafe {
    let ptr: *const i8 = std::ptr::null();
    // let cstr = CStr::from_ptr(ptr);  // UB: ヌルポインタ！

    // 必ず先にヌルを確認する
    if !ptr.is_null() {
        let cstr = CStr::from_ptr(ptr);
    }
}

// 落とし穴 4: CStr は有効なヌル終端文字列を前提とする
unsafe {
    let bytes = [104, 101, 108, 108, 111];  // ヌルなしの "hello"
    let ptr = bytes.as_ptr() as *const i8;
    // let cstr = CStr::from_ptr(ptr);  // UB: ヌル終端がない！

    // 代わりに from_bytes_with_nul を使う
    let bytes_with_nul = b"hello\0";
    let cstr = CStr::from_bytes_with_nul(bytes_with_nul).unwrap();
}
```

## 型の選択ガイド

| 場面 | 型 |
|----------|------|
| C に渡す文字列を作る | `CString` |
| C から文字列を借用する | `&CStr` |
| ファイルパス | `OsString`、`Path` |
| 環境変数 | `OsString` |
| 不透明な C ポインタ | `*mut c_void` に対する newtype |
| C の整数 | `c_int`、`c_long` など |

## チェックリスト

- [ ] 使っている std::ffi の型のドキュメントを読んだか
- [ ] ライフタイムの制約を理解しているか
- [ ] 起こりうるエラー（NulError、UTF-8 エラー）を処理しているか
- [ ] 自分のユースケースにより適した型はないか

## 関連ルール

- `ffi-01`: 文字列には CString/CStr を使う
- `ffi-17`: c_void ではなく不透明型を使う

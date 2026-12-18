---
id: ffi-08
original_id: P.UNS.FFI.08
level: P
impact: HIGH
---

# FFI でエラーを適切に処理する

## 概要

FFI 関数は、C 互換のエラー処理（戻り値のコード、errno、出力パラメータ）を使わなければならない。Rust の Result/Option は FFI 境界を越えられない。

## 根拠

- C には Result も Option もない
- C には例外が存在しない
- C のコードが理解できるパターンを使わなければならない

## 悪い例

```rust
// DON'T: FFI をまたいで Result を返す
#[no_mangle]
pub extern "C" fn bad_open(path: *const c_char) -> Result<Handle, Error> {
    // Result は C 互換ではない！
    unimplemented!()
}

// DON'T: FFI をまたいで Option を返す
#[no_mangle]
pub extern "C" fn bad_find(id: i32) -> Option<*mut Data> {
    // Option<*mut T> は動くかもしれないが、紛らわしい
    unimplemented!()
}
```

## 良い例

```rust
use std::os::raw::{c_char, c_int};

// エラーコード
const SUCCESS: c_int = 0;
const ERR_NULL_PTR: c_int = 1;
const ERR_INVALID_PATH: c_int = 2;
const ERR_FILE_NOT_FOUND: c_int = 3;
const ERR_PERMISSION: c_int = 4;
const ERR_UNKNOWN: c_int = -1;

// DO: エラーコードを返し、結果はポインタ経由で出力する
#[no_mangle]
pub extern "C" fn open_file(
    path: *const c_char,
    out_handle: *mut *mut Handle
) -> c_int {
    if path.is_null() || out_handle.is_null() {
        return ERR_NULL_PTR;
    }

    let path_str = match unsafe { CStr::from_ptr(path) }.to_str() {
        Ok(s) => s,
        Err(_) => return ERR_INVALID_PATH,
    };

    match File::open(path_str) {
        Ok(file) => {
            let handle = Box::into_raw(Box::new(Handle { file }));
            unsafe { *out_handle = handle; }
            SUCCESS
        }
        Err(e) => {
            match e.kind() {
                std::io::ErrorKind::NotFound => ERR_FILE_NOT_FOUND,
                std::io::ErrorKind::PermissionDenied => ERR_PERMISSION,
                _ => ERR_UNKNOWN,
            }
        }
    }
}

// DO: POSIX スタイルの API では errno を使う
#[cfg(unix)]
#[no_mangle]
pub extern "C" fn posix_style_read(
    fd: c_int,
    buf: *mut u8,
    count: usize
) -> isize {
    if buf.is_null() {
        unsafe { *libc::__errno_location() = libc::EINVAL; }
        return -1;
    }

    // ... 読み取りを行う ...
    // エラー時:
    // unsafe { *libc::__errno_location() = error_code; }
    // return -1;

    count as isize
}

// DO: エラーメッセージを取得する関数を提供する
thread_local! {
    static LAST_ERROR: std::cell::RefCell<Option<String>> = std::cell::RefCell::new(None);
}

#[no_mangle]
pub extern "C" fn get_error_message(buf: *mut c_char, len: usize) -> c_int {
    LAST_ERROR.with(|e| {
        if let Some(msg) = e.borrow().as_ref() {
            let bytes = msg.as_bytes();
            let copy_len = std::cmp::min(bytes.len(), len.saturating_sub(1));
            unsafe {
                std::ptr::copy_nonoverlapping(bytes.as_ptr(), buf as *mut u8, copy_len);
                *buf.add(copy_len) = 0;
            }
            SUCCESS
        } else {
            ERR_UNKNOWN
        }
    })
}
```

## エラー処理パターン

| パターン | 用途 |
|---------|-------|
| 戻り値のコード | 単純な成功／失敗 |
| 戻り値のコード + 出力パラメータ | 成功時に値を返す |
| errno | POSIX スタイルの API |
| エラーメッセージ取得関数 | 詳細なエラー情報 |
| スレッドローカルの last-error | Windows スタイルの API |

## チェックリスト

- [ ] C 互換のエラー指示を返しているか
- [ ] 戻り値には出力パラメータを使っているか
- [ ] 詳細なエラー情報を取得する方法があるか
- [ ] 起こりうるすべてのエラーコードを文書化しているか

## 関連ルール

- `ffi-04`: FFI 境界でパニックを処理する
- `safety-10`: 安全性の要件を文書化する

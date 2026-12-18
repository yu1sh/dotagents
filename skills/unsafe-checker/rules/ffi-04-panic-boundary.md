---
id: ffi-04
original_id: P.UNS.FFI.04
level: P
impact: CRITICAL
clippy: panic_in_result_fn
---

# FFI 境界を越えるときのパニックを処理する

## 概要

パニックが FFI 境界を越えてアンワインドしてはならない。`catch_unwind` を使うか、関数を `extern "C-unwind"` にする。

## 根拠

- C のコードをまたいだアンワインドは未定義動作（UB）である
- C には Rust のパニックという概念がない
- C のスタックフレームを破壊し、クラッシュを引き起こしうる
- `panic=abort` でも、`extern "C"` でのアンワインドの試行は UB のままである

## 悪い例

```rust
// DON'T: パニックが C に漏れるのを許す
#[no_mangle]
pub extern "C" fn callback(data: *const u8, len: usize) -> i32 {
    let slice = unsafe { std::slice::from_raw_parts(data, len) };

    // ここでパニックすると UB が起きる！
    let sum: i32 = slice.iter().map(|&x| x as i32).sum();

    // デバッグビルドでオーバーフローによりパニックすると UB！
    process(sum)
}

// DON'T: extern 関数内で unwrap する
#[no_mangle]
pub extern "C" fn parse_config(path: *const c_char) -> i32 {
    let path = unsafe { CStr::from_ptr(path) };
    let config = std::fs::read_to_string(path.to_str().unwrap()).unwrap();  // パニックしうる！
    0
}
```

## 良い例

```rust
use std::panic::{catch_unwind, AssertUnwindSafe};
use std::ffi::CStr;
use std::os::raw::{c_char, c_int};

// DO: FFI 境界でパニックを捕捉する
#[no_mangle]
pub extern "C" fn safe_callback(data: *const u8, len: usize) -> c_int {
    let result = catch_unwind(AssertUnwindSafe(|| {
        if data.is_null() || len == 0 {
            return -1;
        }

        let slice = unsafe { std::slice::from_raw_parts(data, len) };
        let sum: i32 = slice.iter().map(|&x| x as i32).sum();
        sum
    }));

    match result {
        Ok(value) => value,
        Err(_) => {
            // エラーをログに記録し、エラーコードを返す
            eprintln!("Panic caught at FFI boundary");
            -1
        }
    }
}

// DO: 内部では Result ベースの API を使う
#[no_mangle]
pub extern "C" fn parse_config(path: *const c_char) -> c_int {
    let result = catch_unwind(AssertUnwindSafe(|| -> Result<(), Box<dyn std::error::Error>> {
        let path = unsafe { CStr::from_ptr(path) }.to_str()?;
        let _config = std::fs::read_to_string(path)?;
        Ok(())
    }));

    match result {
        Ok(Ok(())) => 0,
        Ok(Err(e)) => {
            eprintln!("Error: {}", e);
            -1
        }
        Err(_) => {
            eprintln!("Panic in parse_config");
            -2
        }
    }
}

// DO: C を挟んで Rust から Rust を呼ぶ場合は "C-unwind" を使う
#[no_mangle]
pub extern "C-unwind" fn rust_callback_can_unwind() {
    // Rust から C を経由して呼ばれるなら、パニックしても問題ない
    // "C-unwind" ABI はアンワインドを許可する
    panic!("This is allowed");
}
```

## FFI エラー処理パターン

```rust
// エラーコードを定義する
const SUCCESS: c_int = 0;
const ERR_NULL_PTR: c_int = -1;
const ERR_INVALID_UTF8: c_int = -2;
const ERR_IO: c_int = -3;
const ERR_PANIC: c_int = -99;

// 詳細なエラー用のスレッドローカル
thread_local! {
    static LAST_ERROR: std::cell::RefCell<Option<String>> = std::cell::RefCell::new(None);
}

fn set_error(msg: String) {
    LAST_ERROR.with(|e| *e.borrow_mut() = Some(msg));
}

#[no_mangle]
pub extern "C" fn get_last_error() -> *const c_char {
    LAST_ERROR.with(|e| {
        e.borrow().as_ref().map(|s| s.as_ptr() as *const c_char)
            .unwrap_or(std::ptr::null())
    })
}
```

## チェックリスト

- [ ] extern "C" 関数で catch_unwind を使っているか
- [ ] FFI 関数内で unwrap/expect を避けているか
- [ ] エラー条件ではエラーコードを返しているか
- [ ] C を挟む Rust から Rust への呼び出しに "C-unwind" の利用を検討したか

## 関連ルール

- `ffi-08`: FFI でエラーを適切に処理する
- `safety-01`: パニック安全性

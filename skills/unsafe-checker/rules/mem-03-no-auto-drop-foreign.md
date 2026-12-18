---
id: mem-03
original_id: P.UNS.MEM.03
level: P
impact: CRITICAL
---

# String/Vec に他のプロセスのメモリを自動的に drop させない

## 概要

Rust のアロケータの外で確保されたメモリから、`String`、`Vec`、`Box` を作ってはならない。これらは誤ったデアロケータでメモリを解放しようとする。

## 根拠

`String`、`Vec`、`Box` は、メモリが Rust のグローバルアロケータで確保されたものと仮定する。drop されると `dealloc` を呼び出す。メモリが C の `malloc`、別のアロケータ、または共有メモリから来たものだと、未定義動作を引き起こす。

## 悪い例

```rust
// DON'T: C が確保したメモリから String を作る
extern "C" {
    fn c_get_string() -> *mut std::os::raw::c_char;
}

fn bad_string() -> String {
    unsafe {
        let ptr = c_get_string();
        // BAD: String は Rust のアロケータで解放しようとする
        String::from_raw_parts(ptr as *mut u8, len, cap)
    }
}

// DON'T: 外部のメモリから Vec を作る
fn bad_vec(ptr: *mut u8, len: usize) -> Vec<u8> {
    // BAD: Vec がこのメモリを誤った方法で解放する
    unsafe { Vec::from_raw_parts(ptr, len, len) }
}

// DON'T: 共有メモリを Box でラップする
fn bad_box(shared_ptr: *mut Data) -> Box<Data> {
    // BAD: Box が共有メモリを解放しようとする！
    unsafe { Box::from_raw(shared_ptr) }
}
```

## 良い例

```rust
use std::ffi::CStr;

extern "C" {
    fn c_get_string() -> *mut std::os::raw::c_char;
    fn c_free_string(s: *mut std::os::raw::c_char);
}

// DO: データを Rust が所有する領域にコピーする
fn good_string() -> String {
    unsafe {
        let ptr = c_get_string();
        let cstr = CStr::from_ptr(ptr);
        let result = cstr.to_string_lossy().into_owned();
        c_free_string(ptr);  // 正しいデアロケータで解放する
        result
    }
}

// DO: 正しいデアロケータを呼び出すラッパーを使う
struct CString {
    ptr: *mut std::os::raw::c_char,
}

impl Drop for CString {
    fn drop(&mut self) {
        unsafe { c_free_string(self.ptr); }
    }
}

// DO: 借用ビューにはスライスを使い、所有権は取らない
fn good_slice(ptr: *const u8, len: usize) -> &'static [u8] {
    // 借用するだけで、所有はしない
    unsafe { std::slice::from_raw_parts(ptr, len) }
}

// DO: 共有メモリには、生ポインタか独自のラッパーを使う
struct SharedBuffer {
    ptr: *mut u8,
    len: usize,
}

impl SharedBuffer {
    fn as_slice(&self) -> &[u8] {
        unsafe { std::slice::from_raw_parts(self.ptr, self.len) }
    }
}

impl Drop for SharedBuffer {
    fn drop(&mut self) {
        // 共有メモリはアンマップし、デアロケートはしない
        // munmap(self.ptr, self.len);
    }
}
```

## メモリアロケーションの互換性

| アロケータ | Rust の Vec/String/Box を使えるか？ |
|-----------|------------------------------|
| Rust のグローバルアロケータ | 使える |
| C の malloc | 使えない - C の free を呼ぶラッパーを使う |
| C++ の new | 使えない - C++ の delete を呼ぶラッパーを使う |
| カスタムアロケータ | 使えない - allocator_api を使う |
| mmap/共有メモリ | 使えない - munmap を使う |
| スタック/static | 使えない - 決して「解放」しない |

## チェックリスト

- [ ] このメモリを確保したのは誰か？
- [ ] Rust のグローバルアロケータで確保されたものか？
- [ ] そうでない場合、正しく解放する独自の Drop があるか？
- [ ] データをコピーしているのか、所有権を取っているのか？

## 関連ルール

- `mem-02`: 他のプロセスのメモリを変更しない
- `ffi-03`: ラップした C ポインタに Drop を実装する
- `ffi-07`: 外部コードに渡す型に Drop を実装しない

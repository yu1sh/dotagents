---
id: mem-02
original_id: P.UNS.MEM.02
level: P
impact: CRITICAL
---

# 他のプロセスや動的ライブラリのメモリ変数を変更しない

## 概要

他のプロセスや動的にロードされたライブラリが持つメモリを、直接操作してはならない。適切な IPC や FFI の仕組みを使う。

## 根拠

- 他のプロセスは別のアドレス空間を持つため、現代の OS では直接アクセスできない
- 共有メモリには、明示的なセットアップと同期が必要である
- 動的ライブラリのメモリには、尊重しなければならない所有権（ownership）のルールがある
- これらに違反すると、未定義動作やセキュリティ脆弱性を引き起こす

## 悪い例

```rust
// DON'T: 他のプロセスのメモリに直接アクセスしようとする
fn bad_cross_process(ptr: *mut i32) {
    // 他のプロセスから来たこのポインタは、自分のアドレス空間では意味を持たない
    unsafe { *ptr = 42; }  // 未定義動作またはクラッシュ
}

// DON'T: ライブラリの内部を変更する
extern "C" {
    static mut LIBRARY_INTERNAL: i32;
}

fn bad_library_access() {
    // ライブラリの内部を変更すると、カプセル化が壊れる
    unsafe { LIBRARY_INTERNAL = 100; }  // ライブラリの状態を破壊するかもしれない
}
```

## 良い例

```rust
// DO: プロセス間通信には適切な IPC を使う
use std::io::{Read, Write};
use std::os::unix::net::UnixStream;

fn ipc_communication() -> std::io::Result<()> {
    let mut stream = UnixStream::connect("/tmp/socket")?;
    stream.write_all(b"message")?;
    Ok(())
}

// DO: 共有メモリは適切な同期とともに使う
#[cfg(unix)]
fn shared_memory_example() {
    use std::sync::atomic::{AtomicI32, Ordering};

    // 共有メモリ領域を適切にセットアップする
    // let shm = mmap shared memory...

    // 同期にはアトミック操作を使う
    let shared: &AtomicI32 = /* ... */;
    shared.store(42, Ordering::Release);
}

// DO: ライブラリとのやり取りには適切な FFI を使う
mod ffi {
    extern "C" {
        pub fn library_set_value(value: i32);
        pub fn library_get_value() -> i32;
    }
}

fn proper_library_access() {
    unsafe {
        ffi::library_set_value(42);
        let value = ffi::library_get_value();
    }
}

// DO: 動的ライブラリには Rust の libloading を使う
fn dynamic_library() -> Result<(), Box<dyn std::error::Error>> {
    let lib = unsafe { libloading::Library::new("mylib.so")? };
    let func: libloading::Symbol<extern "C" fn(i32) -> i32> =
        unsafe { lib.get(b"my_function")? };
    let result = func(42);
    Ok(())
}
```

## メモリの所有権ルール

| メモリの種類 | 所有者 | 安全なアクセス方法 |
|-------------|-------|-------------|
| スタック変数 | 現在の関数 | 直接 |
| ヒープ（Box、Vec） | Rust のアロケータ | スマートポインタ経由 |
| static | プログラム | 適切な同期を伴う |
| 共有メモリ | 複数のプロセス | アトミック操作、ミューテックス |
| ライブラリのメモリ | ライブラリ | ライブラリの API 経由 |
| FFI で確保されたもの | C のアロケータ | C の解放関数経由 |

## チェックリスト

- [ ] このメモリを確保したのは誰か？
- [ ] 解放する責任を持つのは誰か？
- [ ] 共有アクセスに対して適切な同期が行われているか？
- [ ] 境界を越えるアクセスに、正しい API を使っているか？

## 関連ルール

- `mem-03`: String/Vec に他のプロセスのメモリを drop させない
- `ffi-03`: ラップした C ポインタに Drop を実装する

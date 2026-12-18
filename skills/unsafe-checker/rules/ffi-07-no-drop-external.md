---
id: ffi-07
original_id: P.UNS.FFI.07
level: P
impact: HIGH
---

# 外部コードに渡す型に Drop を実装しない

## 概要

外部コードがライフタイムを管理する型には、`Drop` を実装しない。実装すると、Rust と外部コードの双方が解放しようとする。

## 根拠

- 外部コード（C ライブラリ）がデータの所有権を取ることがある
- Rust も drop しようとすると、二重解放になる
- 所有権の境界を明確にする必要がある

## 悪い例

```rust
// DON'T: 外部コードが解放する型に Drop を実装する
#[repr(C)]
struct EventHandler {
    callback: extern "C" fn(i32),
    user_data: *mut c_void,
}

impl Drop for EventHandler {
    fn drop(&mut self) {
        // BAD: C ライブラリがすでに user_data を解放していたらどうなるか
        unsafe { libc::free(self.user_data); }
    }
}

extern "C" {
    // C が所有権を取り、使い終わったら EventHandler を解放する
    fn register_handler(h: *mut EventHandler);
}

fn bad_register() {
    let handler = EventHandler { /* ... */ };
    let ptr = Box::into_raw(Box::new(handler));
    unsafe {
        register_handler(ptr);
        // C のコードがこれを解放し、Rust の Drop も実行されると二重解放になる
    }
}
```

## 良い例

```rust
// DO: ライフタイムが外部で管理される型には Drop を実装しない
#[repr(C)]
struct EventHandler {
    callback: extern "C" fn(i32),
    user_data: *mut c_void,
}
// Drop は実装しない - ライフタイムは C ライブラリが管理する

extern "C" {
    fn register_handler(h: *mut EventHandler);
    fn unregister_handler(h: *mut EventHandler);
}

// DO: いつ drop して安全かを把握する Rust 型でラップする
struct RegisteredHandler {
    ptr: *mut EventHandler,
    registered: bool,
}

impl RegisteredHandler {
    fn register(handler: EventHandler) -> Self {
        let ptr = Box::into_raw(Box::new(handler));
        unsafe { register_handler(ptr); }
        Self { ptr, registered: true }
    }

    fn unregister(&mut self) {
        if self.registered {
            unsafe { unregister_handler(self.ptr); }
            self.registered = false;
        }
    }
}

impl Drop for RegisteredHandler {
    fn drop(&mut self) {
        self.unregister();
        // まだ自分が所有している場合にのみ解放する
        if !self.registered {
            unsafe { drop(Box::from_raw(self.ptr)); }
        }
    }
}

// DO: 明示的に制御するには ManuallyDrop を使う
use std::mem::ManuallyDrop;

fn explicit_ownership() {
    let handler = ManuallyDrop::new(EventHandler { /* ... */ });
    let ptr = &*handler as *const EventHandler as *mut EventHandler;
    unsafe {
        register_handler(ptr);
        // handler は C が所有するので、Rust 側で drop しない
    }
}
```

## 所有権パターン

| パターン | 所有者 | Rust の Drop |
|---------|----------|------------|
| Rust が作成し、Rust が解放 | Rust | あり |
| Rust が作成し、C が解放 | C | なし |
| C が作成し、C が解放 | C | なし（ラッパーを使う） |
| C が作成し、Rust が解放 | Rust | あり（ラッパー内） |

## チェックリスト

- [ ] この型のメモリを誰が解放するか
- [ ] 外部コードが解放するなら、Drop を避けているか
- [ ] 所有権が条件付きなら、それを追跡しているか
- [ ] 所有権を移譲するときに ManuallyDrop または forget() を使っているか

## 関連ルール

- `ffi-03`: ラップした C ポインタに Drop を実装する（逆のケース）
- `mem-03`: String/Vec に外部のメモリを drop させない

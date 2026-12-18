---
id: ffi-18
original_id: P.UNS.FFI.18
level: P
impact: HIGH
---

# トレイトオブジェクトを C インターフェースに渡さない

## 概要

トレイトオブジェクト（`dyn Trait`）は、C と互換性のない Rust 固有のレイアウト（vtable を伴うファットポインタ）を持つ。

## 根拠

- トレイトオブジェクトは「ファットポインタ」である: データポインタ + vtable ポインタ
- C は薄いポインタ（単一のポインタ）を期待する
- vtable のレイアウトは Rust のバージョン間で安定していない
- C から Rust の vtable のメソッドを呼び出すことはできない

## 悪い例

```rust
// DON'T: トレイトオブジェクトを C に渡す
trait Handler {
    fn handle(&self, data: i32);
}

extern "C" {
    // これは動かない - dyn Handler はファットポインタである！
    fn set_handler(h: *const dyn Handler);
}

// DON'T: トレイトオブジェクトを FFI 構造体に格納する
#[repr(C)]
struct BadCallback {
    handler: *const dyn Handler,  // C 互換ではない！
}
```

## 良い例

```rust
use std::os::raw::{c_int, c_void};

// DO: user_data を持つ関数ポインタを使う（トランポリンパターン）
type HandlerFn = extern "C" fn(data: c_int, user_data: *mut c_void);

extern "C" {
    fn set_handler(handler: HandlerFn, user_data: *mut c_void);
}

trait Handler {
    fn handle(&self, data: i32);
}

fn register_handler<H: Handler + 'static>(handler: H) {
    // handler を Box に入れる
    let boxed: Box<H> = Box::new(handler);
    let user_data = Box::into_raw(boxed) as *mut c_void;

    extern "C" fn trampoline<H: Handler>(data: c_int, user_data: *mut c_void) {
        let handler = unsafe { &*(user_data as *const H) };
        handler.handle(data as i32);
    }

    unsafe {
        set_handler(trampoline::<H>, user_data);
    }
}

// DO: 可能なら具象型を使う
struct ConcreteHandler {
    multiplier: i32,
}

impl Handler for ConcreteHandler {
    fn handle(&self, data: i32) {
        println!("{}", data * self.multiplier);
    }
}

// DO: 必要なら C 互換の vtable を手動で作る
#[repr(C)]
struct HandlerVtable {
    handle: extern "C" fn(this: *const c_void, data: c_int),
    drop: extern "C" fn(this: *mut c_void),
}

#[repr(C)]
struct CCompatibleHandler {
    data: *mut c_void,
    vtable: *const HandlerVtable,
}

impl CCompatibleHandler {
    fn new<H: Handler + 'static>(handler: H) -> Self {
        extern "C" fn handle_impl<H: Handler>(this: *const c_void, data: c_int) {
            let handler = unsafe { &*(this as *const H) };
            handler.handle(data as i32);
        }

        extern "C" fn drop_impl<H: Handler>(this: *mut c_void) {
            unsafe { drop(Box::from_raw(this as *mut H)); }
        }

        static VTABLE: HandlerVtable = HandlerVtable {
            handle: handle_impl::<ConcreteHandler>,  // 具象型が必要
            drop: drop_impl::<ConcreteHandler>,
        };

        Self {
            data: Box::into_raw(Box::new(handler)) as *mut c_void,
            vtable: &VTABLE,
        }
    }

    fn handle(&self, data: i32) {
        unsafe {
            ((*self.vtable).handle)(self.data, data as c_int);
        }
    }
}

impl Drop for CCompatibleHandler {
    fn drop(&mut self) {
        unsafe {
            ((*self.vtable).drop)(self.data);
        }
    }
}
```

## トレイトオブジェクトが使えない理由

```
Rust のトレイトオブジェクト (*const dyn Handler):
[データポインタ][vtable ポインタ]  <- 64 ビットで 16 バイト

C のポインタ (void*):
[ポインタ]  <- 64 ビットで 8 バイト

サイズが一致しない！
```

## トレイトオブジェクトの代替手段

| 避ける型 | 代わりに使うもの |
|------------|-----|
| `dyn Trait` | 関数ポインタ + user_data |
| `Box<dyn Trait>` | Box に入れた具象型 + トランポリン |
| `&dyn Trait` | C 互換の vtable 構造体 |
| `Arc<dyn Trait>` | 参照カウントのラッパー |

## チェックリスト

- [ ] FFI の境界を越えてトレイトオブジェクトを渡していないか？
- [ ] 代わりに具象型を使えないか？
- [ ] コールバックにトランポリンパターンを使ったか？
- [ ] vtable が必要な場合、それは C 互換か？

## 関連ルール

- `ffi-16`: トランポリンパターンによるクロージャの C への受け渡し
- `ffi-14`: 型は安定したレイアウトを持つべきである

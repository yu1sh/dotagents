---
id: ffi-16
original_id: P.UNS.FFI.16
level: P
impact: HIGH
---

# Rust のクロージャを C に渡すときはデータとコードを分離する

## 概要

C のコールバックは、キャプチャした状態を持たない関数ポインタである。Rust のクロージャを C に渡すには、「トランポリン」パターンを使って関数ポインタとクロージャのデータを分離する。

## 根拠

- Rust のクロージャは状態をキャプチャできる（ラムダのように）
- C の関数ポインタは単なるアドレスで、状態を持たない
- 状態は `void*` の user_data を介して別途渡さなければならない

## 悪い例

```rust
// DON'T: クロージャを直接渡そうとする
extern "C" {
    fn set_callback(cb: fn(i32) -> i32);  // キャプチャしないものにしか使えない！
}

fn bad_closure() {
    let multiplier = 2;
    let closure = |x| x * multiplier;  // multiplier をキャプチャしている

    // これはコンパイルできない - クロージャは fn ポインタではない
    // set_callback(closure);
}

// DON'T: クロージャを関数ポインタに transmute する
fn bad_transmute() {
    let closure = |x: i32| x * 2;
    let fp: fn(i32) -> i32 = unsafe { std::mem::transmute(closure) };
    // UB: クロージャのサイズは 0 でないことがある
}
```

## 良い例

```rust
use std::os::raw::c_void;
use std::ffi::c_int;

// user_data を持つ C のコールバックシグネチャ
type CCallback = extern "C" fn(value: c_int, user_data: *mut c_void) -> c_int;

extern "C" {
    fn set_callback(cb: CCallback, user_data: *mut c_void);
    fn remove_callback();
}

// DO: トランポリンパターンを使う
fn good_closure<F: FnMut(i32) -> i32>(mut closure: F) {
    // クロージャに処理を転送するトランポリン関数
    extern "C" fn trampoline<F: FnMut(i32) -> i32>(
        value: c_int,
        user_data: *mut c_void,
    ) -> c_int {
        let closure = unsafe { &mut *(user_data as *mut F) };
        closure(value as i32) as c_int
    }

    let user_data = &mut closure as *mut F as *mut c_void;

    unsafe {
        set_callback(trampoline::<F>, user_data);
        // 重要: コールバックが削除されるまで closure は生存していなければならない！
    }
}

// DO: 'static なライフタイムのためにクロージャを Box に入れる
struct CallbackHandle {
    closure: Box<dyn FnMut(i32) -> i32>,
}

impl CallbackHandle {
    fn new<F: FnMut(i32) -> i32 + 'static>(closure: F) -> Self {
        Self { closure: Box::new(closure) }
    }

    fn register(&mut self) {
        extern "C" fn trampoline(value: c_int, user_data: *mut c_void) -> c_int {
            let closure = unsafe { &mut *(user_data as *mut Box<dyn FnMut(i32) -> i32>) };
            closure(value as i32) as c_int
        }

        let user_data = &mut self.closure as *mut _ as *mut c_void;
        unsafe { set_callback(trampoline, user_data); }
    }
}

impl Drop for CallbackHandle {
    fn drop(&mut self) {
        unsafe { remove_callback(); }
        // これでクロージャを安全に drop できる
    }
}

// 使用例
fn example() {
    let multiplier = 2;
    let mut handle = CallbackHandle::new(move |x| x * multiplier);
    handle.register();
    // コールバックが不要になるまで handle は生存していなければならない
}
```

## トランポリンパターン

```
Rust のクロージャ: |x| x * captured_value
     |
     v
+-----------------+     +-----------------+
| トランポリン関数 | --> | クロージャのデータ |
| (キャプチャなし) |     | (captured_value)|
+-----------------+     +-----------------+
     |                         ^
     |    user_data ポインタ    |
     +-------------------------+

C から見えるもの: 関数ポインタ + void* user_data
```

## チェックリスト

- [ ] クロージャは状態をキャプチャしているか？
- [ ] トランポリンパターンを使っているか？
- [ ] クロージャのデータは十分長く生存するか？
- [ ] クロージャを drop する前に登録を解除しているか？

## 関連ルール

- `ffi-03`: リソースラッパーに Drop を実装する
- `ffi-10`: コールバックのスレッド安全性

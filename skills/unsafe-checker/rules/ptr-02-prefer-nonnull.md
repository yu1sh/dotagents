---
id: ptr-02
original_id: P.UNS.PTR.02
level: P
impact: MEDIUM
---

# *mut T よりも NonNull<T> を優先する

## 概要

ポインタが null になってはならない場合は、`*mut T` の代わりに `NonNull<T>` を使う。これにより null ポインタ最適化が有効になり、意図も明確になる。

## 根拠

- `NonNull<T>` は、型のレベルで非 null を保証する
- ニッチ最適化が有効になる: `Option<NonNull<T>>` は `*mut T` と同じサイズになる
- 不変条件が型システムの上で明示される
- `T` について共変（`&T` と同様）であり、たいていはそれが望ましい

## 悪い例

```rust
// DON'T: ポインタが常に非 null なのに *mut を使う
struct MyBox<T> {
    ptr: *mut T,  // 不変条件: 決して null ではないが、強制されていない
}

impl<T> MyBox<T> {
    pub fn new(value: T) -> Self {
        let ptr = Box::into_raw(Box::new(value));
        // ptr は非 null であることが保証されているが、型には表れていない
        Self { ptr }
    }

    pub fn get(&self) -> &T {
        // null チェックを追加するか、不変条件を文書化する必要がある
        unsafe { &*self.ptr }
    }
}
```

## 良い例

```rust
use std::ptr::NonNull;

// DO: ポインタが決して null にならない場合は NonNull を使う
struct MyBox<T> {
    ptr: NonNull<T>,  // 型が非 null を保証する
}

impl<T> MyBox<T> {
    pub fn new(value: T) -> Self {
        let ptr = Box::into_raw(Box::new(value));
        // SAFETY: Box::into_raw は決して null を返さない
        let ptr = unsafe { NonNull::new_unchecked(ptr) };
        Self { ptr }
    }

    pub fn get(&self) -> &T {
        // SAFETY: NonNull により ptr が有効であることが保証される
        unsafe { self.ptr.as_ref() }
    }
}

impl<T> Drop for MyBox<T> {
    fn drop(&mut self) {
        // SAFETY: ptr は Box::into_raw から作られた
        unsafe { drop(Box::from_raw(self.ptr.as_ptr())); }
    }
}

// DO: Option によるニッチ最適化
struct OptionalBox<T> {
    ptr: Option<NonNull<T>>,  // *mut T と同じサイズ！
}
```

## NonNull の API

```rust
use std::ptr::NonNull;

// NonNull の作成
let ptr: NonNull<i32> = NonNull::new(raw_ptr).expect("null pointer");
let ptr: NonNull<i32> = unsafe { NonNull::new_unchecked(raw_ptr) };
let ptr: NonNull<i32> = NonNull::dangling();  // ZST や未初期化のため

// NonNull の使用
let raw: *mut i32 = ptr.as_ptr();
let reference: &i32 = unsafe { ptr.as_ref() };
let mut_ref: &mut i32 = unsafe { ptr.as_mut() };

// キャスト
let ptr: NonNull<u8> = ptr.cast::<u8>();
```

## 代わりに *mut T を使う場合

- null が有効な値、または想定される値である場合
- null を返しうる C のコードとの FFI
- 変性が問題になる場合（NonNull は共変であり、不変性が必要な場合がある）

## チェックリスト

- [ ] ポインタは null になりうるか？ ならないなら NonNull を使う
- [ ] null ポインタ最適化が必要か？
- [ ] 変性は、自分のユースケースに対して正しいか？

## 関連ルール

- `ptr-03`: 変性と所有権の表現に PhantomData を使う
- `safety-06`: 公開 API で生ポインタを公開しない

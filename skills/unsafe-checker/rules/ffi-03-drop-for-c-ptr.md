---
id: ffi-03
original_id: P.UNS.FFI.03
level: P
impact: CRITICAL
---

# メモリを管理する C ポインタをラップする Rust 型には Drop を実装する

## 概要

メモリを所有する C ポインタをラップするときは、`Drop` を実装して、対応する C の解放関数を呼び出す。

## 根拠

- C が確保したメモリは、対応する C の関数で解放しなければならない
- Rust のデフォルトの drop は外部のメモリをクリーンアップしない
- リソースリークと二重解放は FFI でよくあるバグである

## 悪い例

```rust
extern "C" {
    fn create_resource() -> *mut Resource;
    fn free_resource(r: *mut Resource);
}

// DON'T: Drop のないラッパー
struct ResourceHandle {
    ptr: *mut Resource,
}

impl ResourceHandle {
    fn new() -> Self {
        Self {
            ptr: unsafe { create_resource() }
        }
    }
    // メモリリーク！ ptr が解放されない
}

// DON'T: ヌルの処理を忘れる
impl Drop for BadHandle {
    fn drop(&mut self) {
        unsafe {
            free_resource(self.ptr);  // ptr がヌルならクラッシュする！
        }
    }
}
```

## 良い例

```rust
use std::ptr::NonNull;

extern "C" {
    fn create_resource() -> *mut Resource;
    fn free_resource(r: *mut Resource);
}

// DO: Drop を持つ適切なラッパー
struct ResourceHandle {
    ptr: NonNull<Resource>,
}

impl ResourceHandle {
    fn new() -> Option<Self> {
        let ptr = unsafe { create_resource() };
        NonNull::new(ptr).map(|ptr| Self { ptr })
    }

    fn as_ptr(&self) -> *mut Resource {
        self.ptr.as_ptr()
    }
}

impl Drop for ResourceHandle {
    fn drop(&mut self) {
        // SAFETY: ptr は create_resource で確保されており、
        // まだ解放されていない
        unsafe {
            free_resource(self.ptr.as_ptr());
        }
    }
}

// 二重解放を招く意図しないコピーを防ぐ
impl !Clone for ResourceHandle {}

// DO: 所有権の移譲を文書化する
impl ResourceHandle {
    /// ハンドルを消費して生ポインタを返す。
    ///
    /// リソースの解放は呼び出し側の責任となる。
    fn into_raw(self) -> *mut Resource {
        let ptr = self.ptr.as_ptr();
        std::mem::forget(self);  // Drop を実行しない
        ptr
    }

    /// 生ポインタからハンドルを作る。
    ///
    /// # Safety
    ///
    /// ptr は create_resource() で確保されたもので、
    /// まだ解放されていてはならない。
    unsafe fn from_raw(ptr: *mut Resource) -> Option<Self> {
        NonNull::new(ptr).map(|ptr| Self { ptr })
    }
}
```

## 複数リソースを扱う完全なパターン

```rust
struct Connection {
    handle: NonNull<c_void>,
}

struct Statement<'conn> {
    handle: NonNull<c_void>,
    _conn: std::marker::PhantomData<&'conn Connection>,
}

impl Connection {
    fn prepare(&self, sql: &str) -> Option<Statement<'_>> {
        let handle = unsafe { db_prepare(self.handle.as_ptr(), sql.as_ptr()) };
        NonNull::new(handle).map(|handle| Statement {
            handle,
            _conn: std::marker::PhantomData,
        })
    }
}

impl Drop for Connection {
    fn drop(&mut self) {
        // Statement は Connection より先に drop しなければならない
        // PhantomData によりコンパイル時に保証される
        unsafe { db_close(self.handle.as_ptr()); }
    }
}

impl Drop for Statement<'_> {
    fn drop(&mut self) {
        unsafe { db_finalize(self.handle.as_ptr()); }
    }
}
```

## チェックリスト

- [ ] ラッパーは C のリソースを所有しているか
- [ ] 正しい C の解放関数を呼ぶ Drop を実装したか
- [ ] ヌルポインタを処理したか
- [ ] 二重解放を避けるため Clone/Copy を禁止したか
- [ ] 所有権の移譲メソッド（into_raw/from_raw）を検討したか

## 関連ルール

- `mem-03`: String/Vec に外部のメモリを drop させない
- `ffi-07`: 外部コードに渡す型に Drop を実装しない

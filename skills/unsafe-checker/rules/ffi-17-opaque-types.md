---
id: ffi-17
original_id: P.UNS.FFI.17
level: P
impact: MEDIUM
---

# C の不透明型には c_void ではなく専用の不透明型ポインタを使う

## 概要

不透明な C のハンドルに `*mut c_void` を使う代わりに、型安全性を提供する専用のマーカー型を作る。

## 根拠

- `*mut c_void` はあらゆるポインタを受け付けるため、ハンドルを取り違えやすい
- 専用の型を使うと、ミスをコンパイル時に検出できる
- コードが自己文書化される
- 誤った解放関数の使用を防げる

## 悪い例

```rust
use std::ffi::c_void;

extern "C" {
    fn create_database() -> *mut c_void;
    fn create_connection() -> *mut c_void;
    fn execute(conn: *mut c_void, query: *const i8);
    fn close_database(db: *mut c_void);
    fn close_connection(conn: *mut c_void);
}

fn bad_usage() {
    let db = unsafe { create_database() };
    let conn = unsafe { create_connection() };

    // BUG: conn を渡すべき場所に db を渡している - 問題なくコンパイルできてしまう！
    unsafe { execute(db, b"SELECT 1\0".as_ptr() as *const i8) };

    // BUG: close 関数が違う - 問題なくコンパイルできてしまう！
    unsafe { close_connection(db) };
    unsafe { close_database(conn) };
}
```

## 良い例

```rust
use std::marker::PhantomData;

// DO: 不透明なマーカー型を定義する
#[repr(C)]
pub struct Database {
    _private: [u8; 0],
    _marker: PhantomData<(*mut u8, std::marker::PhantomPinned)>,
}

#[repr(C)]
pub struct Connection {
    _private: [u8; 0],
    _marker: PhantomData<(*mut u8, std::marker::PhantomPinned)>,
}

extern "C" {
    fn create_database() -> *mut Database;
    fn create_connection(db: *mut Database) -> *mut Connection;
    fn execute(conn: *mut Connection, query: *const i8) -> i32;
    fn close_database(db: *mut Database);
    fn close_connection(conn: *mut Connection);
}

fn good_usage() {
    let db = unsafe { create_database() };
    let conn = unsafe { create_connection(db) };

    // コンパイルエラー: expected *mut Connection, found *mut Database
    // unsafe { execute(db, b"SELECT 1\0".as_ptr() as *const i8) };

    // 正しい使い方
    unsafe { execute(conn, b"SELECT 1\0".as_ptr() as *const i8) };

    unsafe { close_connection(conn) };
    unsafe { close_database(db) };
}

// DO: 安全な Rust の型でラップする
pub struct SafeDatabase {
    ptr: *mut Database,
}

impl SafeDatabase {
    pub fn new() -> Option<Self> {
        let ptr = unsafe { create_database() };
        if ptr.is_null() { None } else { Some(Self { ptr }) }
    }

    pub fn connect(&self) -> Option<SafeConnection<'_>> {
        let ptr = unsafe { create_connection(self.ptr) };
        if ptr.is_null() { None } else { Some(SafeConnection { ptr, _db: PhantomData }) }
    }
}

impl Drop for SafeDatabase {
    fn drop(&mut self) {
        unsafe { close_database(self.ptr); }
    }
}

pub struct SafeConnection<'db> {
    ptr: *mut Connection,
    _db: PhantomData<&'db SafeDatabase>,
}

impl SafeConnection<'_> {
    pub fn execute(&self, query: &str) -> Result<(), ()> {
        let query = std::ffi::CString::new(query).map_err(|_| ())?;
        let result = unsafe { execute(self.ptr, query.as_ptr()) };
        if result == 0 { Ok(()) } else { Err(()) }
    }
}

impl Drop for SafeConnection<'_> {
    fn drop(&mut self) {
        unsafe { close_connection(self.ptr); }
    }
}
```

## 不透明型のパターン

```rust
// サイズ 0 の配列により、値を構築できなくなる
// PhantomData により、適切な変性と、必要に応じて !Send/!Sync が保証される
#[repr(C)]
pub struct OpaqueHandle {
    _private: [u8; 0],
    _marker: PhantomData<(*mut u8, std::marker::PhantomPinned)>,
}
```

## チェックリスト

- [ ] 別々のハンドル型に `*mut c_void` を使っていないか？
- [ ] 専用の型を使えばバグを防げないか？
- [ ] 不透明なポインタを安全な Rust の型でラップしたか？
- [ ] 型によって、ハンドルと関数の正しい組み合わせが強制されているか？

## 関連ルール

- `ffi-02`: std::ffi のドキュメントを読む
- `ffi-03`: ラップしたポインタに Drop を実装する

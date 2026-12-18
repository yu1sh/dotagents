---
id: ffi-09
original_id: P.UNS.FFI.09
level: P
impact: MEDIUM
---

# 安全な C 関数を呼ぶときは生ポインタではなく参照を使う

## 概要

ヌルポインタを必要としない C 関数をラップするときは、安全なラッパーで Rust の参照を使い、非ヌルをコンパイル時に強制する。

## 根拠

- 参照は非ヌルを保証する
- 参照はライフタイムを追跡できる
- 生ポインタは unsafe な FFI 層にとどめるべきである
- 安全な Rust API は安全な型を使うべきである

## 悪い例

```rust
extern "C" {
    fn c_process(data: *const u8, len: usize);
}

// DON'T: 安全な API で生ポインタを公開する
pub fn process(data: *const u8, len: usize) {
    // 呼び出し側がヌルを渡すかもしれない！
    unsafe { c_process(data, len); }
}

// DON'T: 安全にできるのに unsafe 関数にする
pub unsafe fn process_unsafe(data: *const u8, len: usize) {
    // なぜ呼び出し側に unsafe を強いるのか？
    c_process(data, len);
}
```

## 良い例

```rust
extern "C" {
    fn c_process(data: *const u8, len: usize);
    fn c_modify(data: *mut Data);
    fn c_optional(data: *const Data);  // ヌルでもよい
}

// DO: 安全な API にはスライス参照を使う
pub fn process(data: &[u8]) {
    // 参照は非ヌルを保証する
    // スライスは有効な長さを保証する
    unsafe { c_process(data.as_ptr(), data.len()); }
}

// DO: 排他アクセスには &mut を使う
pub fn modify(data: &mut Data) {
    // 可変参照は次を保証する:
    // - 非ヌル
    // - 排他アクセス
    // - 使用期間中は有効
    unsafe { c_modify(data as *mut Data); }
}

// DO: ヌルを許すパラメータには Option<&T> を使う
pub fn optional(data: Option<&Data>) {
    let ptr = data.map(|d| d as *const Data).unwrap_or(std::ptr::null());
    unsafe { c_optional(ptr); }
}

// DO: FFI の型を安全な Rust の型でラップする
pub struct SafeHandle(*mut c_void);

impl SafeHandle {
    pub fn new() -> Option<Self> {
        let ptr = unsafe { create_handle() };
        if ptr.is_null() {
            None
        } else {
            Some(Self(ptr))
        }
    }

    // メソッドは生ポインタではなく &self または &mut self を取る
    pub fn do_something(&self) {
        unsafe { handle_operation(self.0); }
    }
}
```

## 参照とポインタの相互変換

```rust
// 参照からポインタへ
fn ref_to_ptr(r: &Data) -> *const Data {
    r as *const Data
}

fn mut_ref_to_ptr(r: &mut Data) -> *mut Data {
    r as *mut Data
}

// スライスからポインタへ
fn slice_to_ptr(s: &[u8]) -> (*const u8, usize) {
    (s.as_ptr(), s.len())
}

// ポインタから参照へ（unsafe）
unsafe fn ptr_to_ref<'a>(p: *const Data) -> &'a Data {
    &*p
}

unsafe fn ptr_to_mut<'a>(p: *mut Data) -> &'a mut Data {
    &mut *p
}
```

## 生ポインタを使う場面

- FFI 宣言（`extern "C"`）
- unsafe な境界層の実装
- ヌルが有効な値である場合
- 指す先が有効な Rust の値でない可能性がある場合（例: 未初期化）

## チェックリスト

- [ ] このパラメータはポインタではなく参照にできないか
- [ ] unsafe 層でヌルを確認しているか
- [ ] 安全な API に生ポインタが含まれていないか
- [ ] ヌルを許す参照には Option<&T> を使っているか

## 関連ルール

- `safety-06`: 生ポインタを公開 API に露出させない
- `ffi-02`: std::ffi のドキュメントを読む

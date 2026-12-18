---
id: ptr-04
original_id: G.UNS.PTR.01
level: G
impact: HIGH
clippy: cast_ptr_alignment
---

# ミスアライメントな型にキャストしたポインタをデリファレンスしない

## 概要

ポインタを別の型にキャストするときは、結果のポインタが対象の型に対して適切にアラインメントされていることを確認する。

## 根拠

ミスアライメントなポインタのデリファレンスは、ほとんどのアーキテクチャで未定義動作である。アラインメントされていないアクセスをサポートするアーキテクチャでも、性能の低下や微妙なバグを引き起こすことがある。

## 悪い例

```rust
// DON'T: アラインメントを確認せずにキャストする
fn bad_cast(bytes: &[u8]) -> u32 {
    // BAD: bytes は u32 にアラインメントされていないかもしれない
    let ptr = bytes.as_ptr() as *const u32;
    unsafe { *ptr }  // ミスアライメントなら UB！
}

// DON'T: 構造体のレイアウトを仮定する
#[repr(C)]
struct Header {
    flags: u8,
    value: u32,  // 構造体内のオフセット 4 にアラインメントされる
}

fn bad_field_access(bytes: &[u8]) -> u32 {
    let header = bytes.as_ptr() as *const Header;
    // bytes が 4 バイトアラインメントされていても、
    // Header のアラインメントが想定と異なれば失敗しうる
    unsafe { (*header).value }
}
```

## 良い例

```rust
// DO: ミスアライメントの可能性があるデータには read_unaligned を使う
fn good_cast(bytes: &[u8]) -> u32 {
    assert!(bytes.len() >= 4);
    let ptr = bytes.as_ptr() as *const u32;
    // SAFETY: 4 バイトを読むだけで、read_unaligned ではアラインメントは問題にならない
    unsafe { ptr.read_unaligned() }
}

// DO: キャストの前にアラインメントを確認する
fn good_aligned_cast(bytes: &[u8]) -> Option<&u32> {
    if bytes.len() >= 4 && bytes.as_ptr() as usize % std::mem::align_of::<u32>() == 0 {
        // SAFETY: 長さとアラインメントを確認済み
        Some(unsafe { &*(bytes.as_ptr() as *const u32) })
    } else {
        None
    }
}

// DO: 移植可能なバイト変換には from_ne_bytes を使う
fn good_from_bytes(bytes: &[u8]) -> u32 {
    u32::from_ne_bytes(bytes[..4].try_into().unwrap())
}

// DO: 安全な transmute には bytemuck を使う
// use bytemuck::{Pod, Zeroable};
// let value: u32 = bytemuck::pod_read_unaligned(bytes);

// DO: アラインメント境界で分割するには align_to を使う
fn process_aligned(bytes: &[u8]) {
    let (prefix, aligned, suffix) = unsafe { bytes.align_to::<u32>() };
    // prefix と suffix はアラインメントされていない部分
    // aligned は適切にアラインメントされた &[u32]
}
```

## アラインメント確認のヘルパー

```rust
fn is_aligned<T>(ptr: *const u8) -> bool {
    ptr as usize % std::mem::align_of::<T>() == 0
}

/// ポインタを次のアラインメントされたアドレスに切り上げる
fn align_up<T>(ptr: *const u8) -> *const u8 {
    let align = std::mem::align_of::<T>();
    let addr = ptr as usize;
    let aligned = (addr + align - 1) & !(align - 1);
    aligned as *const u8
}
```

## アーキテクチャに関する注意

| アーキテクチャ | ミスアライメントなアクセス |
|------|-------------------|
| x86/x64 | 動作するが遅い |
| ARM | UB、トラップするか誤った結果になりうる |
| RISC-V | UB、トラップしうる |
| WASM | UB |

## チェックリスト

- [ ] このポインタのキャストで、アラインメント要件が変わっていないか？
- [ ] 元のポインタはアラインメントされていることが保証されているか？
- [ ] 代わりに read_unaligned を使うべきではないか？
- [ ] 安全な変換方法（from_ne_bytes）を使えないか？

## 関連ルール

- `mem-01`: 適切なデータレイアウトを選ぶ
- `ffi-13`: データレイアウトの一貫性を保つ

---
id: ffi-11
original_id: P.UNS.FFI.11
level: P
impact: HIGH
clippy: unaligned_references
---

# #[repr(packed)] 構造体のフィールドを参照するときの UB に注意する

## 概要

`#[repr(packed)]` 構造体のフィールドへの参照は、そのフィールドがミスアライメントしている場合は未定義動作（UB）になる。代わりに生ポインタと `read_unaligned`/`write_unaligned` を使う。

## 根拠

- packed 構造体にはパディングがないため、フィールドがミスアライメントしていることがある
- 参照はアラインメントされていなければならず、ミスアライメントした参照は UB である
- 暗黙の参照（メソッド呼び出し、match）でも UB になりうる

## 悪い例

```rust
#[repr(C, packed)]
struct Packet {
    header: u8,
    value: u32,   // ミスアライメント！ オフセットは 4 ではなく 1
    data: u64,    // ミスアライメント！ オフセットは 8 ではなく 5
}

fn bad_reference(p: &Packet) -> &u32 {
    &p.value  // UB: ミスアライメントした参照を作っている！
}

fn bad_match(p: &Packet) {
    match p.value {  // UB: match が参照を作る
        0 => {},
        _ => {},
    }
}

fn bad_method(p: &Packet) {
    p.value.to_string();  // UB: メソッド呼び出しが参照を作る
}

fn bad_borrow(p: &mut Packet) {
    let v = &mut p.value;  // UB: ミスアライメントした可変参照
    *v = 42;
}
```

## 良い例

```rust
#[repr(C, packed)]
struct Packet {
    header: u8,
    value: u32,
    data: u64,
}

// DO: 値をコピーして取り出す
fn good_read(p: &Packet) -> u32 {
    p.value  // 値をコピーするだけで、参照は作られない
}

// DO: 生ポインタには addr_of! を使う（Rust 2021 以降）
fn good_ptr_read(p: &Packet) -> u32 {
    // SAFETY: read_unaligned がミスアライメントを扱う
    unsafe {
        std::ptr::addr_of!(p.value).read_unaligned()
    }
}

// DO: 書き込みには addr_of_mut! を使う
fn good_ptr_write(p: &mut Packet, value: u32) {
    // SAFETY: write_unaligned がミスアライメントを扱う
    unsafe {
        std::ptr::addr_of_mut!(p.value).write_unaligned(value);
    }
}

// DO: アクセサメソッドを用意する
impl Packet {
    fn value(&self) -> u32 {
        unsafe { std::ptr::addr_of!(self.value).read_unaligned() }
    }

    fn set_value(&mut self, value: u32) {
        unsafe { std::ptr::addr_of_mut!(self.value).write_unaligned(value); }
    }

    fn data(&self) -> u64 {
        unsafe { std::ptr::addr_of!(self.data).read_unaligned() }
    }
}

// DO: バイト配列 + from_ne_bytes の利用を検討する
#[repr(C, packed)]
struct PacketBytes {
    header: u8,
    value: [u8; 4],  // バイトとして格納する
    data: [u8; 8],
}

impl PacketBytes {
    fn value(&self) -> u32 {
        u32::from_ne_bytes(self.value)  // 安全で、アラインメントの問題がない
    }
}
```

## 安全な代替手段

```rust
// 代替案 1: packed を使わない
#[repr(C)]
struct AlignedPacket {
    header: u8,
    _pad: [u8; 3],
    value: u32,
    data: u64,
}

// 代替案 2: zerocopy crate を使う
// use zerocopy::{AsBytes, FromBytes};

// 代替案 3: bytemuck を使う
// use bytemuck::{Pod, Zeroable};
```

## チェックリスト

- [ ] packed 構造体のフィールドへの参照を作っていないか？
- [ ] フィールドアクセスに addr_of! / addr_of_mut! を使っているか？
- [ ] read_unaligned / write_unaligned を使っているか？
- [ ] バイト配列による表現のほうが安全ではないか？

## 関連ルール

- `ptr-04`: ミスアライメントしたポインタをデリファレンスしない
- `mem-01`: 適切なデータレイアウトを選ぶ

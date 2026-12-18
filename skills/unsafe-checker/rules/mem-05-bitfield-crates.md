---
id: mem-05
original_id: P.UNS.MEM.05
level: P
impact: MEDIUM
---

# ビットフィールドにはサードパーティの crate を使う

## 概要

複雑なビットフィールド操作では、手作業のビット操作の代わりに、`bitflags`、`bitvec`、`modular-bitfield` などの crate を使う。

## 根拠

- 手作業のビット操作はミスを起こしやすい
- オフセット、マスク、エンディアンを間違えやすい
- crate は型安全でテスト済みの抽象化を提供する
- proc-macro の crate は効率的なコードを生成する

## 悪い例

```rust
// DON'T: 手作業でビットフィールドを操作する
struct Flags(u32);

impl Flags {
    const READ: u32 = 1 << 0;
    const WRITE: u32 = 1 << 1;
    const EXECUTE: u32 = 1 << 2;

    fn has_read(&self) -> bool {
        (self.0 & Self::READ) != 0
    }

    fn set_read(&mut self) {
        self.0 |= Self::READ;
    }

    fn clear_read(&mut self) {
        self.0 &= !Self::READ;  // ! を付け忘れやすい
    }
}

// DON'T: FFI のために手作業で packed ビットフィールドを作る
#[repr(C)]
struct PackedHeader {
    data: u32,
}

impl PackedHeader {
    // ミスを起こしやすい: シフト量やマスクの値を間違える
    fn version(&self) -> u8 {
        ((self.data >> 24) & 0xFF) as u8
    }

    fn flags(&self) -> u16 {
        ((self.data >> 8) & 0xFFFF) as u16
    }

    fn tag(&self) -> u8 {
        (self.data & 0xFF) as u8
    }
}
```

## 良い例

```rust
// DO: フラグ集合には bitflags を使う
use bitflags::bitflags;

bitflags! {
    #[derive(Debug, Clone, Copy, PartialEq, Eq)]
    struct Flags: u32 {
        const READ = 1 << 0;
        const WRITE = 1 << 1;
        const EXECUTE = 1 << 2;
        const RW = Self::READ.bits() | Self::WRITE.bits();
    }
}

fn use_flags() {
    let mut flags = Flags::READ | Flags::WRITE;
    flags.insert(Flags::EXECUTE);
    flags.remove(Flags::WRITE);

    if flags.contains(Flags::READ) {
        println!("Readable");
    }
}

// DO: packed 構造には modular-bitfield を使う
use modular_bitfield::prelude::*;

#[bitfield]
#[repr(C)]
struct PackedHeader {
    tag: B8,      // 8 ビット
    flags: B16,   // 16 ビット
    version: B8,  // 8 ビット
}

fn use_packed() {
    let header = PackedHeader::new()
        .with_version(1)
        .with_flags(0x1234)
        .with_tag(0xAB);

    assert_eq!(header.version(), 1);
    assert_eq!(header.flags(), 0x1234);
}

// DO: 任意のビット操作には bitvec を使う
use bitvec::prelude::*;

fn use_bitvec() {
    let mut bits = bitvec![u8, Msb0; 0; 16];
    bits.set(0, true);
    bits.set(7, true);

    let byte: u8 = bits[0..8].load_be();
    assert_eq!(byte, 0b1000_0001);
}
```

## 推奨される crate

| crate | 用途 | 特徴 |
|-------|----------|----------|
| `bitflags` | フラグ集合（C の enum のようなもの） | 型安全、const、derive |
| `modular-bitfield` | packed 構造体のフィールド | proc マクロ、repr(C) |
| `bitvec` | 任意長のビット配列 | スライス、イテレーション |
| `packed_struct` | バイナリプロトコルの構造体 | エンディアン、derive |
| `deku` | バイナリのパース | derive、読み書き |

## チェックリスト

- [ ] 複数のビットフラグを操作しているか？ → `bitflags` を使う
- [ ] フィールドをバイトに詰め込んでいるか？ → `modular-bitfield` または `packed_struct` を使う
- [ ] バイナリプロトコルを扱っているか？ → `deku` を検討する
- [ ] 手作業のほうが本当に単純か？

## 関連ルール

- `mem-01`: 適切なデータレイアウトを選ぶ
- `ffi-13`: データレイアウトの一貫性を保つ

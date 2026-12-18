---
id: mem-01
original_id: P.UNS.MEM.01
level: P
impact: HIGH
---

# 構造体/タプル/enum に適切なデータレイアウトを選ぶ

## 概要

C とのやり取り、メモリマッピング、特定の保証が必要な場合は、`#[repr(...)]` 属性でデータレイアウトを制御する。

## 根拠

Rust のデフォルトのレイアウトは未規定で、コンパイラのバージョン間で変わりうる。FFI、永続化、低レベルのメモリ操作では、予測可能なレイアウトが必要である。

## repr 属性

| 属性 | 用途 |
|-----------|----------|
| `#[repr(C)]` | C 互換のレイアウト、フィールド順が安定 |
| `#[repr(transparent)]` | 単一フィールドの構造体で、フィールドと同じレイアウト |
| `#[repr(packed)]` | パディングなし（アラインメント = 1）、参照に注意！ |
| `#[repr(align(N))]` | 最小アラインメントを N バイトにする |
| `#[repr(u8)]`、`#[repr(i32)]` など | enum の判別値の型 |

## 悪い例

```rust
// DON'T: Rust の構造体レイアウトが C と一致すると仮定する
struct BadFFI {
    a: u8,
    b: u32,
    c: u8,
}
// Rust はフィールドを並べ替えたり、C と異なるパディングを入れたりすることがある

// DON'T: リスクを理解せずに packed を使う
#[repr(packed)]
struct Dangerous {
    a: u8,
    b: u32,
}

fn bad_ref(d: &Dangerous) -> &u32 {
    &d.b  // UB: アラインメントされていない参照を作っている！
}
```

## 良い例

```rust
// DO: FFI には repr(C) を使う
#[repr(C)]
struct GoodFFI {
    a: u8,
    b: u32,
    c: u8,
}
// 保証される配置: a はオフセット 0、パディングは 1-3、b はオフセット 4、c はオフセット 8、パディングは 9-11

// DO: newtype には repr(transparent) を使う
#[repr(transparent)]
struct Wrapper(u32);
// u32 と同じレイアウトが保証され、transmute できる

// DO: repr(packed) は慎重に使い、コピーを介してアクセスする
#[repr(C, packed)]
struct PackedData {
    header: u8,
    value: u32,
}

impl PackedData {
    fn value(&self) -> u32 {
        // アラインメントされていない参照を避けるため、値をコピーして取り出す
        let ptr = std::ptr::addr_of!(self.value);
        // SAFETY: read_unaligned ならアラインメントされていない読み取りでも問題ない
        unsafe { ptr.read_unaligned() }
    }
}

// DO: SIMD やキャッシュライン境界のアラインメントには align を使う
#[repr(C, align(64))]
struct CacheAligned {
    data: [u8; 64],
}

// DO: FFI には enum の判別値の型を指定する
#[repr(u8)]
enum Status {
    Ok = 0,
    Error = 1,
    Unknown = 255,
}
```

## レイアウトの保証

```rust
use std::mem::{size_of, align_of};

#[repr(C)]
struct Example {
    a: u8,   // オフセット 0、サイズ 1
    // パディング: 3 バイト
    b: u32,  // オフセット 4、サイズ 4
    c: u8,   // オフセット 8、サイズ 1
    // パディング: 3 バイト
}

assert_eq!(size_of::<Example>(), 12);
assert_eq!(align_of::<Example>(), 4);

// repr(Rust) なら b, a, c の順に並べ替えられ、サイズが 8 になる可能性がある
```

## チェックリスト

- [ ] この型は FFI で使われるか？ → `#[repr(C)]` を使う
- [ ] これは newtype のラッパーか？ → `#[repr(transparent)]` を検討する
- [ ] 特定のアラインメントが必要か？ → `#[repr(align(N))]` を使う
- [ ] packed を使っているか？ → packed フィールドへの参照は決して作らない

## 関連ルール

- `ffi-13`: カスタム型のデータレイアウトの一貫性を保つ
- `ffi-14`: FFI で使う型は安定したレイアウトを持つべきである
- `ptr-04`: アラインメントに関する考慮事項

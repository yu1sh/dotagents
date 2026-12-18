---
id: ffi-13
original_id: P.UNS.FFI.13
level: P
impact: HIGH
---

# カスタム型のデータレイアウトの一貫性を保つ

## 概要

Rust と C の間で共有する型には、メモリレイアウトが C の期待と一致するように `#[repr(C)]` を付けなければならない。

## 根拠

- Rust のデフォルトのレイアウトは未規定で、変更されうる
- C には標準化された具体的なレイアウト規則がある
- レイアウトが一致しないとメモリ破壊を引き起こす

## 悪い例

```rust
// DON'T: FFI 型に Rust のレイアウトを使う
struct BadStruct {
    a: u8,
    b: u32,
    c: u8,
}
// Rust はより良い詰め込みのために b, a, c の順に並べ替えるかもしれない
// C が期待する並び: a, パディング, b, c, パディング

extern "C" {
    fn use_struct(s: *const BadStruct);  // レイアウト不一致！
}

// DON'T: Rust の enum のレイアウトが C と一致すると仮定する
enum BadEnum {
    A,
    B(i32),
    C { x: u8, y: u8 },
}
// Rust の enum のレイアウトは複雑で、C 互換ではない
```

## 良い例

```rust
// DO: FFI 構造体には repr(C) を使う
#[repr(C)]
struct GoodStruct {
    a: u8,      // オフセット 0
    // パディング 3 バイト
    b: u32,     // オフセット 4
    c: u8,      // オフセット 8
    // パディング 3 バイト
}
// 合計サイズ: 12、アラインメント: 4

// DO: 明示的な判別値を持つ enum には repr(C) を使う
#[repr(C)]
enum GoodEnum {
    A = 0,
    B = 1,
    C = 2,
}
// C の enum { A = 0, B = 1, C = 2 }; と等価

// DO: 複雑な enum にはタグ付き共用体を使う
#[repr(C)]
struct TaggedUnion {
    tag: GoodEnum,
    data: GoodUnionData,
}

#[repr(C)]
union GoodUnionData {
    a: (),         // GoodEnum::A 用
    b: i32,        // GoodEnum::B 用
    c: [u8; 2],    // GoodEnum::C 用
}

// DO: レイアウトをコンパイル時に検証する
const _: () = {
    assert!(std::mem::size_of::<GoodStruct>() == 12);
    assert!(std::mem::align_of::<GoodStruct>() == 4);
};
```

## レイアウトの検証

```rust
use std::mem::{size_of, align_of, offset_of};

#[repr(C)]
struct Verified {
    a: u8,
    b: u32,
    c: u8,
}

// コンパイル時のレイアウト検証
const _: () = {
    assert!(size_of::<Verified>() == 12);
    assert!(align_of::<Verified>() == 4);
    // offset_of! には nightly か crate が必要
    // assert!(offset_of!(Verified, a) == 0);
    // assert!(offset_of!(Verified, b) == 4);
    // assert!(offset_of!(Verified, c) == 8);
};

// 実行時の検証
#[test]
fn verify_layout() {
    assert_eq!(size_of::<Verified>(), 12);
    assert_eq!(align_of::<Verified>(), 4);

    let v = Verified { a: 0, b: 0, c: 0 };
    let base = &v as *const _ as usize;

    assert_eq!(&v.a as *const _ as usize - base, 0);
    assert_eq!(&v.b as *const _ as usize - base, 4);
    assert_eq!(&v.c as *const _ as usize - base, 8);
}
```

## repr のオプション

| 属性 | 効果 |
|-----------|--------|
| `#[repr(C)]` | C 互換のレイアウト |
| `#[repr(C, packed)]` | C のレイアウトでパディングなし |
| `#[repr(C, align(N))]` | C のレイアウトで、アラインメントは最小 N |
| `#[repr(transparent)]` | 単一フィールドと同じレイアウト |
| `#[repr(u8)]` など | enum の判別値の型 |

## チェックリスト

- [ ] すべての FFI 構造体に `#[repr(C)]` を付けているか？
- [ ] すべての FFI enum で明示的な判別値を使っているか？
- [ ] レイアウトが C のヘッダと一致することを検証したか？
- [ ] コンパイル時アサーションを追加したか？

## 関連ルール

- `mem-01`: 適切なデータレイアウトを選ぶ
- `ffi-14`: FFI の型は安定したレイアウトを持つべきである

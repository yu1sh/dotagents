---
id: ptr-06
original_id: G.UNS.PTR.03
level: G
impact: LOW
clippy: ptr_as_ptr
---

# ポインタのキャストには `as` より pointer::cast を使う

## 概要

ポインタの型変換には `as` ではなく `cast()` メソッドを使う。意図が明確になり、プロベナンスを誤って失うことを防げる。

## 根拠

- `cast()` は指す先の型だけを変え、ポインタの他の性質は変えない
- `as` は誤って整数へ変換して戻してしまい、プロベナンスを失いうる
- `cast()` は意図がより明示的になる
- ツールのサポートが充実している（clippy、miri）

## 悪い例

```rust
// DON'T: ポインタのキャストに `as` を使う
fn bad_cast(ptr: *const u8) -> *const i32 {
    ptr as *const i32  // 動くが、意図が分かりにくい
}

// DON'T: 意図しないプロベナンスの喪失
fn bad_roundtrip(ptr: *const u8) -> *const u8 {
    let addr = ptr as usize;   // 整数に変換する
    addr as *const u8          // プロベナンス情報が失われる！
}

// DON'T: `as` キャストを連鎖させる
fn bad_chain(ptr: *const u8) -> *mut i32 {
    ptr as *mut u8 as *mut i32  // 追いにくい
}
```

## 良い例

```rust
// DO: ポインタの型変更には cast() を使う
fn good_cast(ptr: *const u8) -> *const i32 {
    ptr.cast::<i32>()
}

// DO: const から mut への変換には cast_mut() を使う（妥当な場合のみ）
fn good_cast_mut(ptr: *const u8) -> *mut u8 {
    ptr.cast_mut()  // 変更が妥当な場合にだけ使うこと！
}

// DO: mut から const への変換には cast_const() を使う
fn good_cast_const(ptr: *mut u8) -> *const u8 {
    ptr.cast_const()
}

// DO: キャストは明確に連鎖させる
fn good_chain(ptr: *const u8) -> *mut i32 {
    ptr.cast_mut().cast::<i32>()
}

// DO: アドレスの操作には with_addr() を使う（nightly）
#[cfg(feature = "strict_provenance")]
fn good_provenance(ptr: *const u8, new_addr: usize) -> *const u8 {
    ptr.with_addr(new_addr)  // プロベナンスを保持する
}
```

## ポインタメソッド一覧

| メソッド | 変換元 | 変換先 | 備考 |
|--------|------|-----|-------|
| `.cast::<U>()` | `*T` | `*U` | 指す先の型を変更する |
| `.cast_mut()` | `*const T` | `*mut T` | const を外す |
| `.cast_const()` | `*mut T` | `*const T` | const を付ける |
| `.addr()` | `*T` | `usize` | アドレスを取得する（nightly） |
| `.with_addr(usize)` | `*T` | `*T` | アドレスを変更し、プロベナンスを保持する |
| `.map_addr(fn)` | `*T` | `*T` | アドレスを変換する |

## プロベナンスに関する考慮事項

```rust
// プロベナンス = メモリへアクセスする権限

// BAD: プロベナンスが失われる
let ptr: *const u8 = &data as *const u8;
let addr = ptr as usize;
let ptr2 = addr as *const u8;  // ptr2 にはプロベナンスがない！

// GOOD: プロベナンスを保持する（nightly の strict_provenance）
let ptr2 = ptr.with_addr(addr);  // 権限を保持している

// GOOD: プロベナンスが整数を経由する必要があるなら expose/from_exposed を使う
let addr = ptr.expose_addr();  // プロベナンスを「公開」する
let ptr2 = std::ptr::from_exposed_addr(addr);  // 復元する
```

## チェックリスト

- [ ] `cast()` の方が明確な箇所で `as` を使っていないか？
- [ ] 意図せず `usize` を経由して変換していないか？
- [ ] プロベナンスを保持する必要があるか？

## 関連ルール

- `ptr-04`: キャスト時のアラインメントへの配慮
- `ptr-05`: const から mut へ不適切に変換しない

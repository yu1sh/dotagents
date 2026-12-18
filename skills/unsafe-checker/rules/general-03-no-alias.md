---
id: general-03
original_id: G.UNS.01
level: G
impact: MEDIUM
---

# 「unsafe」という性質を持つ型やメソッドにエイリアスを作らない

## 概要

操作の「unsafe」な性質を隠すような、型エイリアス、再エクスポート、ラッパーメソッドを作らない。

## 根拠

Rust における「unsafe」という語は、特別な精査が必要であることを開発者に知らせるシグナルである。このシグナルを隠すとコードレビューが難しくなり、誤用につながりかねない。

## 悪い例

```rust
// DON'T: エイリアスの裏に unsafe を隠す
type SafePointer = *mut u8;  // デリファレンスは依然として unsafe である！

// DON'T: unsafe を「安全に見える」名前でラップする
pub fn get_value(ptr: *const i32) -> i32 {
    unsafe { *ptr }  // 呼び出し側はこれが unsafe だと分からない！
}

// DON'T: unsafe な関数を別名で再エクスポートする
pub use std::mem::transmute as convert;
```

## 良い例

```rust
// DO: API に「unsafe」が見える状態を保つ
pub unsafe fn get_value_unchecked(ptr: *const i32) -> i32 {
    *ptr
}

// DO: 安全なラッパーを提供する場合は、安全性の契約を明確にする
/// ポインタが指す値を返す。
///
/// # Safety
/// ポインタは内部で検証されるため、これは安全である。
pub fn get_value_checked(ptr: *const i32) -> Option<i32> {
    if ptr.is_null() {
        None
    } else {
        // SAFETY: 上で null を検査済み
        Some(unsafe { *ptr })
    }
}

// DO: 生ポインタ型には明確な名前を付ける
type RawHandle = *mut c_void;  // 「Raw」が潜在的な unsafe さを示す
```

## よくある違反

1. ポインタ型を隠す型エイリアスを作る
2. 適切な安全性の分析なしに、unsafe な関数を安全に見える関数でラップする
3. unsafe な関数を「親しみやすい」名前で再エクスポートする

## チェックリスト

- [ ] API は unsafe な操作が見える状態を保っているか？
- [ ] unsafe コードを安全な API でラップする場合、安全性の不変条件は強制されているか？
- [ ] 型エイリアスは、その性質が分かる名前になっているか？

## 関連ルール

- `safety-06`: 公開 API で生ポインタを公開しない
- `safety-09`: unsafe ブロックの前に必ず SAFETY コメントを付ける

---
id: mem-06
original_id: G.UNS.MEM.01
level: G
impact: HIGH
clippy: uninit_assumed_init, uninit_vec
---

# 未初期化メモリには MaybeUninit<T> を使う

## 概要

未初期化メモリを扱うときは、`mem::uninitialized()` や `mem::zeroed()` ではなく `MaybeUninit<T>` を使う。

## 根拠

- `mem::uninitialized()` は非推奨であり、健全ではない
- `mem::zeroed()` は、ゼロが無効な型（参照、NonZero、bool）では UB になる
- `MaybeUninit<T>` は、メモリが未初期化の可能性があることを明確に示す
- コンパイラは初期化の状態に基づいて最適化できる

## 悪い例

```rust
// DON'T: 非推奨の uninitialized を使う
fn bad_uninit<T>() -> T {
    unsafe { std::mem::uninitialized() }  // 非推奨、UB
}

// DON'T: ゼロが無効な型に zeroed を使う
fn bad_zeroed() -> &'static str {
    unsafe { std::mem::zeroed() }  // UB: null 参照
}

fn bad_zeroed_bool() -> bool {
    unsafe { std::mem::zeroed() }  // UB: 0 は有効な bool でないかもしれない
}

// DON'T: transmute で「初期化」する
fn bad_transmute() -> [String; 10] {
    unsafe { std::mem::transmute([0u8; std::mem::size_of::<[String; 10]>()]) }
}

// DON'T: 初期化せずに Vec の長さを設定する
fn bad_vec() -> Vec<String> {
    let mut v = Vec::with_capacity(10);
    unsafe { v.set_len(10); }  // 要素は未初期化！
    v
}
```

## 良い例

```rust
use std::mem::MaybeUninit;

// DO: 初期化を遅らせるには MaybeUninit を使う
fn good_array() -> [String; 10] {
    let mut arr: [MaybeUninit<String>; 10] =
        unsafe { MaybeUninit::uninit().assume_init() };

    for (i, elem) in arr.iter_mut().enumerate() {
        elem.write(format!("item {}", i));
    }

    // SAFETY: すべての要素は上で初期化済み
    unsafe { std::mem::transmute::<_, [String; 10]>(arr) }
}

// DO: 配列には MaybeUninit を使う（array_assume_init のほうが簡潔）
fn good_array_nightly() -> [String; 10] {
    let mut arr: [MaybeUninit<String>; 10] =
        [const { MaybeUninit::uninit() }; 10];

    for (i, elem) in arr.iter_mut().enumerate() {
        elem.write(format!("item {}", i));
    }

    // nightly では: arr.map(|e| unsafe { e.assume_init() })
    unsafe { MaybeUninit::array_assume_init(arr) }
}

// DO: zeroed は、ゼロが有効な型にのみ使う
fn good_zeroed() -> [u8; 1024] {
    // SAFETY: すべてゼロのバイト列は u8 として有効
    unsafe { std::mem::zeroed() }
}

// DO: バッファを適切に初期化する
fn good_vec() -> Vec<u8> {
    let mut v = Vec::with_capacity(1024);

    // 方法 1: デフォルト値でリサイズする
    v.resize(1024, 0);

    // 方法 2: spare_capacity_mut を使う
    let spare = v.spare_capacity_mut();
    for elem in spare.iter_mut().take(1024) {
        elem.write(0);
    }
    unsafe { v.set_len(1024); }

    v
}

// DO: MaybeUninit::uninit_array（nightly）か const 配列を使う
fn good_uninit_array<const N: usize>() -> [MaybeUninit<u8>; N] {
    // stable: 未初期化の配列を作る
    [const { MaybeUninit::uninit() }; N]
}
```

## MaybeUninit の API

```rust
use std::mem::MaybeUninit;

// 作成
let uninit: MaybeUninit<T> = MaybeUninit::uninit();
let zeroed: MaybeUninit<T> = MaybeUninit::zeroed();
let init: MaybeUninit<T> = MaybeUninit::new(value);

// 書き込み
uninit.write(value);  // &mut T を返す

// 読み取り（unsafe）
let value: T = unsafe { uninit.assume_init() };
let ref_: &T = unsafe { uninit.assume_init_ref() };
let mut_: &mut T = unsafe { uninit.assume_init_mut() };

// ポインタアクセス
let ptr: *const T = uninit.as_ptr();
let mut_ptr: *mut T = uninit.as_mut_ptr();
```

## チェックリスト

- [ ] `mem::uninitialized()` を使っているか？ → `MaybeUninit` に置き換える
- [ ] POD でない型に `mem::zeroed()` を使っているか？ → `MaybeUninit` を使う
- [ ] 初期化せずに Vec の長さを設定していないか？ → 適切に初期化する
- [ ] assume_init の前に、すべての MaybeUninit を初期化したか？

## 関連ルール

- `safety-03`: 未初期化メモリを API に露出させない
- `safety-01`: 部分的な初期化におけるパニック安全性

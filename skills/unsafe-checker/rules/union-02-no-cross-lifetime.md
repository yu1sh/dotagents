---
id: union-02
original_id: P.UNS.UNI.02
level: P
impact: CRITICAL
---

# 異なるライフタイムをまたいで union のバリアントを使わない

## 概要

union のあるフィールドに書き込み、ライフタイムが異なる（または異なるライフタイムのデータを参照する）別のフィールドから読み取ってはならない。

## 根拠

union のフィールドは同じメモリを共有する。あるフィールドがライフタイム `'a` の参照を格納していて、それをライフタイム `'b` の参照として読み取ると、ライフタイムの検査を迂回し、ダングリング参照を作れてしまう。

## 悪い例

```rust
// DON'T: union を通してライフタイムを延長する
union LifetimeBypass<'a, 'b> {
    short: &'a str,
    long: &'b str,
}

fn bad_lifetime_extension<'a, 'b>(short: &'a str) -> &'b str {
    let u = LifetimeBypass { short };
    // BAD: 異なるライフタイムで読み取るのは UB
    unsafe { u.long }
}

fn exploit() {
    let long_ref: &'static str;
    {
        let temp = String::from("temporary");
        // ローカル参照を 'static に延長 - ダングリングポインタ！
        long_ref = bad_lifetime_extension(&temp);
    }
    // temp は drop され、long_ref はダングリングになる
    println!("{}", long_ref);  // UB: use after free
}
```

## 良い例

```rust
// DO: すべての参照フィールドに同じライフタイムを使う
union SafeUnion<'a> {
    str_ref: &'a str,
    bytes_ref: &'a [u8],
}

fn safe_conversion<'a>(s: &'a str) -> &'a [u8] {
    let u = SafeUnion { str_ref: s };
    // SAFETY: 両方のフィールドが同じライフタイム 'a を持つ
    // かつ str と [u8] の表現に互換性がある
    unsafe { u.bytes_ref }
}

// より良い: as_bytes() を使うだけでよい
fn better_conversion(s: &str) -> &[u8] {
    s.as_bytes()
}

// DO: 初期化の遅延にはライフタイムの小細工ではなく MaybeUninit を使う
use std::mem::MaybeUninit;

fn delayed_init<T>(init: impl FnOnce() -> T) -> T {
    let mut value: MaybeUninit<T> = MaybeUninit::uninit();
    value.write(init());
    unsafe { value.assume_init() }
}
```

## なぜ危険なのか

Rust のライフタイムシステムは、参照がどれだけ有効かを追跡して use-after-free を防ぐ。union はこれを覆せてしまう。

```
メモリ: ["hello" へのポインタ]

'short として見た union: スタックメモリを指す（関数の実行中は有効）
'long として見た union:  永遠に有効なメモリを指すと主張する

現実: 関数が return した後、ポインタはダングリングになる
```

## 安全な union のパターン

```rust
// パターン 1: すべてのフィールドが同じライフタイムを持つ
union SameLifetime<'a, T, U> {
    a: &'a T,
    b: &'a U,
}

// パターン 2: 参照をまったく含まない
#[repr(C)]
union NoRefs {
    i: i32,
    f: f32,
}

// パターン 3: 所有する値には ManuallyDrop を使う（Drop に注意！）
union OwnedUnion {
    s: std::mem::ManuallyDrop<String>,
    v: std::mem::ManuallyDrop<Vec<u8>>,
}
```

## チェックリスト

- [ ] すべての参照フィールドが同じライフタイムパラメータを持つか？
- [ ] union を通してライフタイムを延長しようとしていないか？（そうなら中止する！）
- [ ] 所有する型で Drop を正しく扱っているか？

## 関連ルール

- `union-01`: C との相互運用以外では union を避ける
- `safety-02`: 安全性の不変条件を検証する

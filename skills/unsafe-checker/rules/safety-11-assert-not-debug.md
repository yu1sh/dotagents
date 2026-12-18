---
id: safety-11
original_id: G.UNS.SAS.02
level: G
impact: MEDIUM
clippy: debug_assert_with_mut_call
---

# unsafe 関数では debug_assert! ではなく assert! を使う

## 概要

`unsafe` 関数、または unsafe ブロックを含む関数では、安全性の不変条件の検査に `debug_assert!` よりも `assert!` を優先する。

## 根拠

`debug_assert!` はリリースビルドではコンパイルで除去される。安全性のために検査する価値のある不変条件なら、違反を検出できるよう、すべてのビルドで検査すべきである。

## 悪い例

```rust
// DON'T: 安全性に不可欠な検査に debug_assert を使う
pub unsafe fn get_unchecked(slice: &[i32], index: usize) -> &i32 {
    debug_assert!(index < slice.len());  // リリースでは消える！
    &*slice.as_ptr().add(index)
}

// DON'T: FFI の安全性を debug_assert に頼る
pub unsafe fn call_c_function(ptr: *const Data) {
    debug_assert!(!ptr.is_null());  // リリースではバグを検出できない
    ffi::process_data(ptr);
}
```

## 良い例

```rust
// DO: 安全性の検査には assert! を使う（性能が許す場合）
pub unsafe fn get_unchecked(slice: &[i32], index: usize) -> &i32 {
    assert!(index < slice.len(), "index {} out of bounds for len {}", index, slice.len());
    &*slice.as_ptr().add(index)
}

// DO: 呼び出し側が責任を負う場合は debug_assert を使う
/// # Safety
/// index は slice.len() 未満でなければならない
pub unsafe fn get_unchecked_fast(slice: &[i32], index: usize) -> &i32 {
    // 責任は呼び出し側にある。debug_assert は開発中のバグ検出を助けるだけ
    debug_assert!(index < slice.len());
    &*slice.as_ptr().add(index)
}

// DO: 内部の安全性には assert、呼び出し側の義務には debug_assert を使う
pub fn get_checked(slice: &[i32], index: usize) -> Option<&i32> {
    if index < slice.len() {
        // SAFETY: index < len を確認したばかり
        // 実際の防御は if の検査なので、ここでは debug_assert で十分
        Some(unsafe {
            debug_assert!(index < slice.len()); // 冗長だが、文書化のためだけに置く
            &*slice.as_ptr().add(index)
        })
    } else {
        None
    }
}
```

## それぞれを使う場面

| アサーション | 使う場面 |
|-----------|----------|
| `assert!` | 不変条件がまだ検査されていない。信頼できない入力で関数が呼ばれる |
| `debug_assert!` | 不変条件は呼び出し側の責任（`# Safety` に文書化済み）。性能が重要 |
| アサーションなし | 不変条件が型や、同じ関数内の事前の検査で強制されている |

## ハイブリッドなアプローチ

```rust
// cfg を使い、安全性と性能を両立させる
pub unsafe fn process(slice: &[u8], index: usize) {
    // テストとデバッグでは常に検査する
    #[cfg(any(test, debug_assertions))]
    assert!(index < slice.len());

    // 任意: 本番向けの用心深いモード
    #[cfg(feature = "paranoid")]
    assert!(index < slice.len());

    // SAFETY: 呼び出し側が index < len を保証する（デバッグ時に検査）
    let ptr = slice.as_ptr().add(index);
    // ...
}
```

## チェックリスト

- [ ] これは安全性に不可欠な不変条件か？
- [ ] 誰がそれを守る責任を負うか（呼び出し側かこの関数か）？
- [ ] 真であることが証明できる場合、アサーションは最適化で除去できるか？
- [ ] アサーションの性能への影響はどの程度か？

## 関連ルール

- `safety-02`: 安全性の不変条件を検証する
- `safety-09`: SAFETY コメント

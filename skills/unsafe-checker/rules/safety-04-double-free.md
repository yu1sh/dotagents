---
id: safety-04
original_id: P.UNS.SAS.04
level: P
impact: CRITICAL
---

# パニック安全性の問題による二重解放を避ける

## 概要

リソースが二重に解放されないようにする。特に、操作中にパニックが起きうる場合に注意する。

## 根拠

二重解放は未定義動作（UB）である。unsafe な操作中のパニックにより、すでに解放されたデータや部分的にしか構築されていないデータに対してデストラクタが実行されることがある。

## 悪い例

```rust
// DON'T: パニック時に二重解放が起きうる
impl<T> MyVec<T> {
    pub fn pop(&mut self) -> Option<T> {
        if self.len == 0 {
            None
        } else {
            self.len -= 1;
            unsafe {
                // この読み取りの後、return の前に何かがパニックすると、
                // Drop がこの要素を再度 drop しようとする
                Some(ptr::read(self.ptr.add(self.len)))
            }
        }
    }
}

// DON'T: ManuallyDrop の誤用による二重解放
fn bad_swap<T>(a: &mut T, b: &mut T) {
    unsafe {
        let tmp = ptr::read(a);
        ptr::write(a, ptr::read(b));  // ここでパニックすると tmp がリークする
        ptr::write(b, tmp);
    }
}
```

## 良い例

```rust
// DO: std::mem::take や swap を使う
fn good_swap<T: Default>(a: &mut T, b: &mut T) {
    std::mem::swap(a, b);  // 安全で正しい
}

// DO: パニック安全性のために ManuallyDrop を使う
use std::mem::ManuallyDrop;

impl<T> MyVec<T> {
    pub fn pop(&mut self) -> Option<T> {
        if self.len == 0 {
            None
        } else {
            self.len -= 1;  // 先にデクリメントする
            unsafe {
                // SAFETY: len をデクリメントしたため、このスロットは
                // Vec の Drop 実装によって再度 drop されることはない
                Some(ptr::read(self.ptr.add(self.len)))
            }
        }
    }
}

// DO: scopeguard または手動のクリーンアップを使う
fn safe_operation<T: Clone>(data: &mut [T], source: &[T]) {
    // パニック時のクリーンアップのために、書き込んだ数を記録する
    let mut written = 0;

    let result = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
        for (i, item) in source.iter().enumerate() {
            data[i] = item.clone();
            written = i + 1;
        }
    }));

    if result.is_err() {
        // パニック時にクリーンアップする（T が特別な処理を必要とする場合）
        // この例では、安全なコードが自動的に処理する
    }
}
```

## 二重解放を避けるパターン

1. **読み取る前に長さをデクリメントする**: Vec の Drop が、読み取った要素に触れなくなる
2. **ManuallyDrop を使う**: Drop が実行されるタイミングを明示的に制御する
3. **std::mem::replace/swap を使う**: ムーブのセマンティクスを安全に実現する代替手段
4. **パニックガード**: アンワインド時に RAII でクリーンアップする

## チェックリスト

- [ ] メモリを読み取った後、「ムーブ済み」として扱われているか？
- [ ] このメモリに対して Drop が実行されるか？ 実行されるべきか？
- [ ] このコードの各時点でパニックが起きたら何が起こるか？
- [ ] 長さ・個数の記録の更新順序は正しいか？

## 関連ルール

- `safety-01`: unsafe コードにおけるパニック安全性
- `ptr-01`: 生ポインタをスレッド間で共有しない

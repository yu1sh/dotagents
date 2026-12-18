---
id: safety-01
original_id: P.UNS.SAS.01
level: P
impact: CRITICAL
clippy: panic_in_result_fn
---

# パニックによるメモリ安全性の問題に注意する

## 概要

unsafe コード内のパニックは、データ構造を不整合な状態のまま残すことがある。そのパニックが捕捉されると、未定義動作（UB）につながる。

## 根拠

パニックが起きると、Rust はスタックをアンワインドしてデストラクタを実行する。unsafe コードがデータを中途半端に変更していた場合、デストラクタが不正な状態を観測しうる。

## 悪い例

```rust
// DON'T: パニックにより Vec が不正な状態のまま残りうる
impl<T> MyVec<T> {
    pub fn push(&mut self, value: T) {
        if self.len == self.cap {
            self.grow();  // アロケーション中にパニックしうる
        }

        unsafe {
            // len をインクリメントした後に Clone::clone() がパニックすると、
            // drop が未初期化メモリを drop しようとする
            self.len += 1;
            ptr::write(self.ptr.add(self.len - 1), value.clone());
        }
    }
}
```

## 良い例

```rust
// DO: 操作の順序を正しくしてパニック安全性を確保する
impl<T> MyVec<T> {
    pub fn push(&mut self, value: T) {
        if self.len == self.cap {
            self.grow();
        }

        unsafe {
            // 先に書き込み、その後 len をインクリメントする
            // 書き込みが何らかの理由でパニックしても、len は有効なまま
            ptr::write(self.ptr.add(self.len), value);
            self.len += 1;  // 書き込みが成功した後にのみインクリメントする
        }
    }
}

// DO: 複雑な操作にはガードを使う
impl<T: Clone> MyVec<T> {
    pub fn extend_from_slice(&mut self, slice: &[T]) {
        self.reserve(slice.len());

        let mut guard = PanicGuard {
            vec: self,
            initialized: 0,
        };

        for item in slice {
            unsafe {
                ptr::write(guard.vec.ptr.add(guard.vec.len + guard.initialized), item.clone());
                guard.initialized += 1;
            }
        }

        // 成功 - len を更新してガードを forget する
        self.len += guard.initialized;
        std::mem::forget(guard);
    }
}

struct PanicGuard<'a, T> {
    vec: &'a mut MyVec<T>,
    initialized: usize,
}

impl<T> Drop for PanicGuard<'_, T> {
    fn drop(&mut self) {
        // パニック時に、途中まで初期化された要素をクリーンアップする
        unsafe {
            for i in 0..self.initialized {
                ptr::drop_in_place(self.vec.ptr.add(self.vec.len + i));
            }
        }
    }
}
```

## 主要なパターン

1. **記録の更新は操作の後に行う**: 長さのインクリメントは書き込みの後にのみ行う
2. **パニックガードを使う**: パニック時にクリーンアップする RAII 型を使う
3. **操作の順序を慎重に決める**: どの時点でパニックが起きても不変条件が保たれるようにする

## チェックリスト

- [ ] このコードの各行でパニックが起きたら何が起こるか？
- [ ] ここからアンワインドしても、すべての不変条件は保たれるか？
- [ ] クリーンアップ用のパニックガードが必要か？

## 関連ルール

- `safety-04`: パニック安全性の問題による二重解放を避ける
- `safety-02`: 安全性の不変条件を検証する

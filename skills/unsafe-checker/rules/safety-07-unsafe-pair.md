---
id: safety-07
original_id: P.UNS.SAS.07
level: P
impact: MEDIUM
---

# 安全なメソッドと並べて、性能のための unsafe 版も提供する

## 概要

安全性の検査を省略する性能重視の操作を提供するときは、検査付きの安全な版と、検査なしの unsafe 版の両方を用意する。

## 根拠

最大限の性能が必要な利用者は unsafe を選択でき、それ以外の利用者はデフォルトで安全性を得られる。これは「デフォルトは安全、unsafe は明示的に選択」という原則に沿っている。

## 悪い例

```rust
// DON'T: unsafe 版だけを提供する
impl<T> MySlice<T> {
    /// インデックスで要素を取得する。
    ///
    /// # Safety
    /// インデックスは範囲内でなければならない。
    pub unsafe fn get(&self, index: usize) -> &T {
        &*self.ptr.add(index)
    }
}

// DON'T: 性能が重要なのに検査付きの版だけを提供する
impl<T> MySlice<T> {
    pub fn get(&self, index: usize) -> Option<&T> {
        if index < self.len {
            Some(unsafe { &*self.ptr.add(index) })
        } else {
            None
        }
    }
    // 欠落: 性能が重要なコード向けの get_unchecked
}
```

## 良い例

```rust
// DO: 両方の版を提供する
impl<T> MySlice<T> {
    /// インデックスで要素を取得し、範囲外なら `None` を返す。
    #[inline]
    pub fn get(&self, index: usize) -> Option<&T> {
        if index < self.len {
            // SAFETY: index < len を確認したばかり
            Some(unsafe { self.get_unchecked(index) })
        } else {
            None
        }
    }

    /// 範囲検査なしでインデックスから要素を取得する。
    ///
    /// # Safety
    ///
    /// 範囲外のインデックスでこのメソッドを呼ぶと未定義動作になる。
    #[inline]
    pub unsafe fn get_unchecked(&self, index: usize) -> &T {
        debug_assert!(index < self.len, "index out of bounds");
        &*self.ptr.add(index)
    }

    /// 要素を取得し、範囲外ならパニックする。
    #[inline]
    pub fn get_or_panic(&self, index: usize) -> &T {
        assert!(index < self.len, "index {} out of bounds for len {}", index, self.len);
        // SAFETY: index < len をアサートしたばかり
        unsafe { self.get_unchecked(index) }
    }
}
```

## 標準ライブラリのパターン

| 安全なメソッド | 対応する unsafe 版 |
|-------------|-------------------|
| `slice.get(i)` | `slice.get_unchecked(i)` |
| `str.chars().nth(i)` | `str.get_unchecked(range)` |
| `vec.pop()` | `vec.set_len()` + `ptr::read` |
| `String::from_utf8()` | `String::from_utf8_unchecked()` |

## 命名規則

- 安全な版: `method_name()`
- unsafe 版: `method_name_unchecked()`
- または: `get()` と `get_unchecked()`

## チェックリスト

- [ ] 安全なメソッドに、ホットパス向けの unsafe 版があるか？
- [ ] unsafe なメソッドに、通常用途向けの安全な代替があるか？
- [ ] 両方のメソッドにトレードオフが文書化されているか？
- [ ] unsafe 版にデバッグ用アサーションが含まれているか？

## 関連ルール

- `general-02`: 性能のために安易に unsafe を使わない
- `safety-09`: SAFETY コメントを付ける

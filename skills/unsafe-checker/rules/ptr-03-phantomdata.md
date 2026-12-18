---
id: ptr-03
original_id: P.UNS.PTR.03
level: P
impact: HIGH
---

# ポインタを含むジェネリクスでは、変性と所有権の表現に PhantomData<T> を使う

## 概要

構造体が生ポインタを持つが、論理的には指す先のデータを所有または借用している場合は、`PhantomData<T>` を使ってその関係をコンパイラに伝える。

## 根拠

生ポインタは、所有権（ownership）やライフタイムの情報を持たない。`PhantomData` を使うと、次のことができる。
- 所有権を示す（`Drop` チェックのため）
- 変性（共変、反変、不変）を制御する
- ライフタイムの省略に関与する

## 悪い例

```rust
// DON'T: PhantomData なしで生ポインタを使う
struct MyVec<T> {
    ptr: *mut T,
    len: usize,
    cap: usize,
}

// 問題点:
// 1. コンパイラは、T の値を「所有している」ことを知らない
// 2. T が未使用だと誤って判断されることがある
// 3. Drop チェックがダングリング参照を許してしまうことがある
```

## 良い例

```rust
use std::marker::PhantomData;
use std::ptr::NonNull;

// DO: PhantomData で所有権を表現する
struct MyVec<T> {
    ptr: NonNull<T>,
    len: usize,
    cap: usize,
    _marker: PhantomData<T>,  // T の値を所有している
}

// 所有するデータ: PhantomData<T>
// 借用するデータ: PhantomData<&'a T>
// 可変に借用するデータ: PhantomData<&'a mut T>
// 関数ポインタ: PhantomData<fn(T)>（反変）

// DO: ライフタイムの関係を表現する
struct Iter<'a, T> {
    ptr: *const T,
    end: *const T,
    _marker: PhantomData<&'a T>,  // 'a の間 T を借用する
}

impl<'a, T> Iterator for Iter<'a, T> {
    type Item = &'a T;

    fn next(&mut self) -> Option<Self::Item> {
        if self.ptr == self.end {
            None
        } else {
            // SAFETY: ptr < end なので、ptr は有効である
            // ライフタイムは PhantomData を通じて 'a に結び付けられている
            let current = unsafe { &*self.ptr };
            self.ptr = unsafe { self.ptr.add(1) };
            Some(current)
        }
    }
}
```

## PhantomData のパターン

| Phantom 型 | 意味 | 変性 |
|--------------|---------|----------|
| `PhantomData<T>` | T を所有する | 共変 |
| `PhantomData<&'a T>` | 'a の間 T を借用する | T について共変、'a について共変 |
| `PhantomData<&'a mut T>` | T を可変に借用する | T について不変、'a について共変 |
| `PhantomData<*const T>` | ポインタを持つだけ | 共変 |
| `PhantomData<*mut T>` | ポインタを持つだけ | 不変 |
| `PhantomData<fn(T)>` | T を消費する | 反変 |
| `PhantomData<fn() -> T>` | T を生成する | 共変 |

## Drop チェック

```rust
use std::marker::PhantomData;

// これは、MyVec を drop すると T の値が drop されうることをコンパイラに伝える
struct MyVec<T> {
    ptr: NonNull<T>,
    _marker: PhantomData<T>,
}

impl<T> Drop for MyVec<T> {
    fn drop(&mut self) {
        // すべての T の値を drop する...
    }
}

// PhantomData<T> がなければ、次のコードが誤ってコンパイルされるかもしれない:
// let x = MyVec::new(&local);
// drop(local);  // 許されれば UB になる
// drop(x);      // drop 済みの local にアクセスしようとする
```

## チェックリスト

- [ ] このポインタ型は、論理的に指す先のデータを所有しているか？
- [ ] ライフタイムの関係を表現する必要があるか？
- [ ] ジェネリックパラメータにどの変性が必要か？
- [ ] この型は drop されるか、また Drop チェックが必要か？

## 関連ルール

- `ptr-02`: *mut T よりも NonNull を優先する
- `safety-05`: Send/Sync 実装の安全性

---
id: general-01
original_id: P.UNS.01
level: P
impact: CRITICAL
---

# コンパイラの安全性チェックを回避するために unsafe を濫用しない

## 概要

unsafe Rust を、借用チェッカーやその他のコンパイラの安全性機構から逃れるための抜け道として使ってはならない。

## 根拠

借用チェッカーはメモリ安全性のバグを防ぐために存在する。`unsafe` で借用チェッカーを回避すると、Rust の安全性の保証が失われ、未定義動作を引き起こしかねない。

## 悪い例

```rust
// DON'T: unsafe で借用チェッカーを回避する
fn bad_alias() {
    let mut data = vec![1, 2, 3];
    let ptr = data.as_mut_ptr();

    // unsafe を使ってエイリアスする可変参照を作っている
    unsafe {
        let ref1 = &mut *ptr;
        let ref2 = &mut *ptr;  // UB: 可変参照が 2 つある！
        *ref1 = 10;
        *ref2 = 20;
    }
}
```

## 良い例

```rust
// DO: 借用チェッカーに逆らわず、協調する
fn good_sequential() {
    let mut data = vec![1, 2, 3];
    data[0] = 10;
    data[0] = 20;  // 順次の変更は問題ない
}

// DO: 必要なら内部可変性を使う
use std::cell::RefCell;

fn good_interior_mut() {
    let data = RefCell::new(vec![1, 2, 3]);
    data.borrow_mut()[0] = 10;
}
```

## unsafe の正当な用途

1. **FFI**: C の関数を呼び出す、または C 互換のインターフェースを実装する
2. **低レベルの抽象化**: コレクションや同期プリミティブの実装
3. **パフォーマンス**: プロファイリングで測定可能な改善が確認でき、かつ安全性を慎重に分析した場合に限る

## チェックリスト

- [ ] まず安全な代替手段をすべて試したか？
- [ ] 借用チェッカーが、本物の設計上の必要を妨げているのか？
- [ ] 借用チェッカーを満たすようにコードを再構成できないか？
- [ ] unsafe が必要な場合、安全性の不変条件を文書化したか？

## 関連ルール

- `general-02`: パフォーマンスのために unsafe を安易に使わない
- `safety-02`: unsafe コードの作者は安全性の不変条件を検証しなければならない

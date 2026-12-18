---
id: safety-02
original_id: P.UNS.SAS.02
level: P
impact: CRITICAL
---

# unsafe コードの作者は安全性の不変条件を検証しなければならない

## 概要

unsafe コードを書くとき、コンパイラが通常強制するすべての安全性の不変条件を守る責任は、書き手が負う。

## 根拠

unsafe ブロックは安全性の要件を無効にするものではない。責任をコンパイラからプログラマへ移すものである。コンパイラが通常検査する内容を、手動で検証しなければならない。

## 検証すべき安全性の不変条件

1. **ポインタの有効性**: null でなく、アラインメントが正しく、有効なメモリを指している
2. **エイリアス**: 可変なエイリアスがない（同じメモリへの `&mut` が 2 つ存在しない）
3. **初期化**: 読み取る前にメモリが初期化されている
4. **ライフタイム**: 参照が参照先より長く生存しない
5. **型の有効性**: データが期待される型の不変条件を満たしている
6. **スレッド安全性**: 並行アクセスに対して適切に同期されている

## 悪い例

```rust
// DON'T: 入力を無条件に信用する
unsafe fn process(ptr: *const Data, len: usize) {
    for i in 0..len {
        // ptr が有効であることも len が正しいことも検証していない！
        let item = &*ptr.add(i);
        process_item(item);
    }
}
```

## 良い例

```rust
// DO: 不変条件を文書化して検証する
/// Data 要素のスライスを処理する。
///
/// # Safety
///
/// - `ptr` は null でなく、`Data` に対してアラインされていなければならない
/// - `ptr` は、`len` 個の連続した初期化済みの `Data` 要素を指していなければならない
/// - この呼び出しの間、メモリは変更されてはならない
/// - `len * size_of::<Data>()` は `isize::MAX` を超えてはならない
unsafe fn process(ptr: *const Data, len: usize) {
    debug_assert!(!ptr.is_null(), "ptr must not be null");
    debug_assert!(ptr.is_aligned(), "ptr must be aligned");

    for i in 0..len {
        // SAFETY: 呼び出し側が、ptr が len 個の有効な要素を指すことを保証する
        let item = &*ptr.add(i);
        process_item(item);
    }
}

// DO: 可能なら安全なラッパーを提供する
fn process_slice(data: &[Data]) {
    // SAFETY: スライスがすべての不変条件を保証する
    unsafe { process(data.as_ptr(), data.len()) }
}
```

## 不変条件の文書化テンプレート

```rust
/// # Safety
///
/// 呼び出し側は次を保証しなければならない。
/// - [各不変条件を列挙する]
/// - [それぞれがなぜ重要かを説明する]
```

## チェックリスト

- [ ] すべての安全性の不変条件を列挙したか？
- [ ] 各不変条件が呼び出し箇所で成り立つことを証明できるか？
- [ ] 可能な箇所にデバッグ用アサーションを追加したか？
- [ ] 不変条件を /// # Safety セクションに文書化したか？

## 関連ルール

- `safety-09`: すべての unsafe ブロックの前に SAFETY コメントを付ける
- `safety-10`: 公開 unsafe 関数のドキュメントに Safety セクションを付ける

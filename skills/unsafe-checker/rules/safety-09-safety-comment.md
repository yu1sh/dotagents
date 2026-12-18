---
id: safety-09
original_id: P.UNS.SAS.09
level: P
impact: CRITICAL
clippy: undocumented_unsafe_blocks
---

# すべての unsafe ブロックの前に SAFETY コメントを付ける

## 概要

すべての `unsafe` ブロックと `unsafe impl` には、その操作が安全である理由を説明する `// SAFETY:` コメントを付けなければならない。

## 根拠

SAFETY コメントは、作者に不変条件を考えさせ、レビュアーが正しさを検証する助けになる。将来のメンテナーにとってのドキュメントにもなる。

## 悪い例

```rust
// DON'T: 説明のない unsafe
fn get_unchecked(slice: &[i32], index: usize) -> i32 {
    unsafe { *slice.get_unchecked(index) }
}

// DON'T: 曖昧で役に立たないコメント
fn bad_comments(ptr: *const i32) -> i32 {
    // これは unsafe だ
    unsafe { *ptr }

    // 信じてほしい
    unsafe { *ptr }

    // 自分が何をしているか分かっているので安全
    unsafe { *ptr }
}
```

## 良い例

```rust
// DO: 安全性の不変条件を説明する
fn get_unchecked(slice: &[i32], index: usize) -> i32 {
    // SAFETY: 呼び出し側が index < slice.len() を保証する
    unsafe { *slice.get_unchecked(index) }
}

// DO: 何が安全にしているのかを具体的に書く
fn read_header(buffer: &[u8]) -> Header {
    assert!(buffer.len() >= std::mem::size_of::<Header>());

    // SAFETY:
    // - buffer.len() >= size_of::<Header>()（上でアサート済み）
    // - buffer は u8 のアラインメントを満たしており、これはどのアラインメントとも互換である
    // - Header は #[repr(C)] で、パディングに関する要件がない
    unsafe {
        std::ptr::read_unaligned(buffer.as_ptr() as *const Header)
    }
}

// DO: unsafe impl を文書化する
struct MySendType(*mut i32);

// SAFETY: このポインタはスレッドローカルストレージを指しており、
// 所有するスレッドからのみアクセスされる。MySendType が送られるのは、
// TLS スロットが適切な同期のもとでスレッド間を移譲される場合だけである。
unsafe impl Send for MySendType {}

// DO: 複雑な不変条件は複数行で書く
fn complex_operation(data: &mut [u8], ranges: &[(usize, usize)]) {
    for &(start, end) in ranges {
        // SAFETY:
        // 1. すべての範囲は、呼び出し元の関数 `validate_ranges()` で
        //    data.len() の範囲内であると検証済み
        // 2. 範囲は互いに重ならない（RangeSet の不変条件）
        // 3. data への &mut アクセスを持っているため、エイリアスはない
        unsafe {
            let ptr = data.as_mut_ptr().add(start);
            std::ptr::write_bytes(ptr, 0, end - start);
        }
    }
}
```

## SAFETY コメントの形式

```rust
// SAFETY: <簡潔な説明>

// 複雑な場合:
// SAFETY:
// - 不変条件 1: 説明
// - 不変条件 2: 説明
// - なぜ守られているか: 説明
```

## 含めるべき内容

1. 安全であるために**成り立っていなければならない不変条件**
2. この特定の呼び出し箇所で、**その不変条件がなぜ成り立つか**
3. 不変条件が破られた場合に**何が起こりうるか**（任意だが有用）

## Clippy の設定

```toml
# clippy.toml
accept-comment-above-statement = true
accept-comment-above-attributes = true
```

## チェックリスト

- [ ] すべての unsafe ブロックに SAFETY コメントがあるか？
- [ ] コメントは、何をするかだけでなく、なぜ安全なのかを説明しているか？
- [ ] 関連するすべての不変条件に触れているか？
- [ ] レビュアーが安全性の論拠を理解できるか？

## 関連ルール

- `safety-02`: 安全性の不変条件を検証する
- `safety-10`: 公開 unsafe 関数のドキュメントに Safety セクションを付ける

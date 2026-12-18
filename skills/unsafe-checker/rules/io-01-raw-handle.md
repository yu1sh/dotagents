---
id: io-01
original_id: P.UNS.FIO.01
level: P
impact: HIGH
---

# 生ハンドルを使うときは I/O 安全性を確保する

## 概要

生のファイルディスクリプタやハンドルを扱うときは、使用している間それが有効であることを保証し、所有権（ownership）を適切に追跡する。

## 根拠

- 生ハンドルは他のコードによって閉じられることがある
- 閉じられたハンドルを使うのは未定義動作である
- ハンドルが再利用されると、データ破壊を引き起こしかねない
- Rust 1.63 以降は I/O 安全性のトレイトを提供している

## 悪い例

```rust
#[cfg(unix)]
mod bad_example {
    use std::os::unix::io::RawFd;

    // DON'T: 所有権なしで生ハンドルを受け取る
    fn bad_read(fd: RawFd) -> std::io::Result<Vec<u8>> {
        // fd が閉じられていたら？ 再利用されていたら？
        let mut buf = vec![0u8; 1024];
        let n = unsafe {
            libc::read(fd, buf.as_mut_ptr() as *mut libc::c_void, buf.len())
        };
        if n < 0 {
            Err(std::io::Error::last_os_error())
        } else {
            buf.truncate(n as usize);
            Ok(buf)
        }
    }

    // DON'T: 所有権を追跡せずに生ハンドルを保持する
    struct BadFileRef {
        fd: RawFd,  // 誰が所有している？ 誰が閉じる？
    }
}
```

## 良い例

```rust
#[cfg(unix)]
mod good_example {
    use std::os::unix::io::{AsFd, BorrowedFd, OwnedFd, FromRawFd, AsRawFd};
    use std::fs::File;

    // DO: 借用してアクセスするには BorrowedFd を使う（Rust 1.63+）
    fn good_read(fd: BorrowedFd<'_>) -> std::io::Result<Vec<u8>> {
        let mut buf = vec![0u8; 1024];
        // BorrowedFd は、この呼び出しの間 fd が有効であることを保証する
        let n = unsafe {
            libc::read(
                fd.as_raw_fd(),
                buf.as_mut_ptr() as *mut libc::c_void,
                buf.len()
            )
        };
        if n < 0 {
            Err(std::io::Error::last_os_error())
        } else {
            buf.truncate(n as usize);
            Ok(buf)
        }
    }

    // DO: 所有するハンドルには OwnedFd を使う
    struct GoodFileOwner {
        fd: OwnedFd,  // ハンドルを所有していることが明確
    }

    impl Drop for GoodFileOwner {
        fn drop(&mut self) {
            // OwnedFd は自動的に閉じる
        }
    }

    // DO: 柔軟性のためにジェネリックな AsFd 境界を使う
    fn generic_read<F: AsFd>(f: &F) -> std::io::Result<Vec<u8>> {
        good_read(f.as_fd())
    }

    // 使用例
    fn example() -> std::io::Result<()> {
        let file = File::open("test.txt")?;

        // BorrowedFd として渡す
        let data = good_read(file.as_fd())?;

        // またはジェネリック関数を使う
        let data = generic_read(&file)?;

        Ok(())
    }

    // DO: 生の fd から所有権を取得する
    fn from_raw(fd: i32) -> Option<GoodFileOwner> {
        if fd < 0 {
            return None;
        }
        // SAFETY: fd が有効であり、所有権が移転されることを呼び出し側が保証する
        let owned = unsafe { OwnedFd::from_raw_fd(fd) };
        Some(GoodFileOwner { fd: owned })
    }
}
```

## I/O 安全性の型（Rust 1.63+）

| 型 | 意味 |
|------|---------|
| `OwnedFd` | ファイルディスクリプタを所有し、drop 時に閉じる |
| `BorrowedFd<'a>` | ライフタイム 'a の間、fd を借用する |
| `RawFd` | 生の整数であり、安全性の保証はない |
| `AsFd` | fd を持つ型のためのトレイト |
| `From<OwnedFd>` | 所有する fd から作成する |
| `Into<OwnedFd>` | 所有する fd に変換する |

## Windows での対応する型

```rust
#[cfg(windows)]
use std::os::windows::io::{
    OwnedHandle, BorrowedHandle, RawHandle,
    AsHandle, FromRawHandle,
    OwnedSocket, BorrowedSocket, RawSocket,
    AsSocket, FromRawSocket,
};
```

## チェックリスト

- [ ] RawFd ではなく BorrowedFd/OwnedFd を使っているか？
- [ ] ハンドルの所有権は明確か？
- [ ] ジェネリックなコードに AsFd トレイトを使っているか？
- [ ] 使用している間、fd が有効であることが保証されているか？

## 関連ルール

- `ffi-03`: リソースラッパーに Drop を実装する
- `safety-02`: 安全性の不変条件を検証する

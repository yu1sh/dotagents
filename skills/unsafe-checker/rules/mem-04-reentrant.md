---
id: mem-04
original_id: P.UNS.MEM.04
level: P
impact: HIGH
---

# C の API やシステムコールは、リエントラントなバージョンを優先する

## 概要

C の関数やシステムコールを呼ぶときは、グローバルな状態によるデータ競合を避けるため、リエントラントな（`_r`）バージョンを使う。

## 根拠

多くの C ライブラリ関数は静的バッファやグローバルな状態を使うため、マルチスレッドのプログラムでは安全でない。リエントラントなバージョンは、代わりに呼び出し側が用意したバッファを使う。

## 悪い例

```rust
use std::ffi::CStr;

extern "C" {
    fn strtok(s: *mut i8, delim: *const i8) -> *mut i8;
    fn localtime(time: *const i64) -> *mut Tm;
    fn rand() -> i32;
}

// DON'T: リエントラントでない関数を使う
fn bad_tokenize(s: &mut [i8]) {
    unsafe {
        let delim = b" \0".as_ptr() as *const i8;
        // strtok は静的バッファを使う - スレッドセーフではない！
        let token = strtok(s.as_mut_ptr(), delim);
    }
}

fn bad_time() {
    unsafe {
        let now: i64 = 0;
        // localtime は静的バッファへのポインタを返す
        let tm = localtime(&now);  // 複数のスレッドから呼ぶとデータ競合が起きる！
    }
}

fn bad_random() -> i32 {
    // rand() はグローバルな状態を使う - スレッドセーフではない
    unsafe { rand() }
}
```

## 良い例

```rust
extern "C" {
    fn strtok_r(s: *mut i8, delim: *const i8, saveptr: *mut *mut i8) -> *mut i8;
    fn localtime_r(time: *const i64, result: *mut Tm) -> *mut Tm;
    fn rand_r(seed: *mut u32) -> i32;
}

// DO: リエントラントなバージョンを使う
fn good_tokenize(s: &mut [i8]) {
    unsafe {
        let delim = b" \0".as_ptr() as *const i8;
        let mut saveptr: *mut i8 = std::ptr::null_mut();
        // strtok_r は呼び出し側が用意した saveptr を使う
        let token = strtok_r(s.as_mut_ptr(), delim, &mut saveptr);
    }
}

fn good_time() {
    unsafe {
        let now: i64 = 0;
        let mut result: Tm = std::mem::zeroed();
        // localtime_r は呼び出し側が用意したバッファに書き込む
        localtime_r(&now, &mut result);
    }
}

fn good_random(seed: &mut u32) -> i32 {
    // rand_r は呼び出し側が用意したシードを使う
    unsafe { rand_r(seed) }
}

// さらに良い: Rust の標準ライブラリを使う
fn best_time() {
    use std::time::SystemTime;
    let now = SystemTime::now();  // スレッドセーフ！
}

fn best_random() -> u32 {
    use rand::Rng;
    rand::thread_rng().gen()  // スレッドセーフ！
}
```

## リエントラントでない主な関数

| リエントラントでない関数 | リエントラントな関数 | Rust での代替 |
|---------------|-----------|------------------|
| `strtok` | `strtok_r` | `str::split` |
| `localtime` | `localtime_r` | `chrono` crate |
| `gmtime` | `gmtime_r` | `chrono` crate |
| `ctime` | `ctime_r` | `chrono` crate |
| `rand` | `rand_r` | `rand` crate |
| `strerror` | `strerror_r` | `std::io::Error` |
| `getenv` | なし（本質的に競合する） | `std::env::var`（アトミックではない） |
| `readdir` | `readdir_r` | `std::fs::read_dir` |
| `gethostbyname` | `getaddrinfo` | `std::net::ToSocketAddrs` |

## チェックリスト

- [ ] グローバルな状態を使うかもしれない C の関数を呼んでいないか？
- [ ] `_r` のリエントラントなバージョンはあるか？
- [ ] Rust の標準ライブラリに代替手段はあるか？
- [ ] どちらもない場合、同期が必要か？

## 関連ルール

- `ffi-10`: エクスポートする関数はスレッドセーフでなければならない
- `ptr-01`: 生ポインタをスレッド間で共有しない

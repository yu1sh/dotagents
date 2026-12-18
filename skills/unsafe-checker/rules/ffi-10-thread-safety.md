---
id: ffi-10
original_id: P.UNS.FFI.10
level: P
impact: CRITICAL
---

# エクスポートする Rust 関数はスレッド安全に設計する

## 概要

`#[no_mangle] extern "C"` で C にエクスポートした関数は、複数のスレッドから呼ばれる可能性がある。スレッド安全であることを保証する。

## 根拠

- C のコードは Rust のスレッド安全性の保証を知らない
- C は任意のスレッドから関数を呼び出しうる
- グローバル状態は同期しなければならない
- 競合状態は未定義動作である

## 悪い例

```rust
// DON'T: 同期されていないグローバル状態
static mut COUNTER: i32 = 0;

#[no_mangle]
pub extern "C" fn increment() -> i32 {
    unsafe {
        COUNTER += 1;  // 複数スレッドから呼ばれるとデータ競合！
        COUNTER
    }
}

// DON'T: 単一スレッドを前提にしたスレッドローカル
thread_local! {
    static CONFIG: RefCell<Config> = RefCell::new(Config::default());
}

#[no_mangle]
pub extern "C" fn set_config(value: i32) {
    // スレッドごとに別の config になる！
    // C の呼び出し側はそれを期待しているか？
    CONFIG.with(|c| c.borrow_mut().value = value);
}

// DON'T: グローバルに Send でない型を置く
static mut HANDLE: Option<Rc<Data>> = None;  // Rc は Send ではない！
```

## 良い例

```rust
use std::sync::atomic::{AtomicI32, Ordering};
use std::sync::{Mutex, OnceLock};

// DO: 単純なカウンタにはアトミックを使う
static COUNTER: AtomicI32 = AtomicI32::new(0);

#[no_mangle]
pub extern "C" fn increment() -> i32 {
    COUNTER.fetch_add(1, Ordering::SeqCst) + 1
}

// DO: 複雑な状態には Mutex を使う
static CONFIG: OnceLock<Mutex<Config>> = OnceLock::new();

fn get_config() -> &'static Mutex<Config> {
    CONFIG.get_or_init(|| Mutex::new(Config::default()))
}

#[no_mangle]
pub extern "C" fn set_config_value(value: i32) -> i32 {
    match get_config().lock() {
        Ok(mut config) => {
            config.value = value;
            0  // 成功
        }
        Err(_) => -1  // ロックが poisoned
    }
}

// DO: スレッド安全性の要件を文書化する
/// ライブラリを初期化する。スレッド安全ではない。
/// 他の関数より前に、メインスレッドから 1 回だけ呼ぶこと。
#[no_mangle]
pub extern "C" fn init() -> i32 {
    // 1 回限りの初期化
    0
}

/// データを処理する。スレッド安全。
/// 複数のスレッドから同時に呼び出してよい。
#[no_mangle]
pub extern "C" fn process(data: *const u8, len: usize) -> i32 {
    // ローカルな状態か、同期されたグローバルだけを使う
    0
}

// DO: スレッド安全でない API は明示する
/// 単一スレッド専用のハンドル。
///
/// # Thread Safety
///
/// このハンドルは、作成したスレッドからのみ使用しなければならない。
struct SingleThreadHandle {
    data: *mut Data,
    _not_send: std::marker::PhantomData<*const ()>,  // !Send
}
```

## 同期パターン

| パターン | ユースケース |
|---------|----------|
| `AtomicT` | 単純なカウンタ、フラグ |
| `Mutex<T>` | 複雑な共有状態 |
| `RwLock<T>` | 読み取りが多い共有状態 |
| `OnceLock<T>` | 遅延評価の 1 回限りの初期化 |
| `thread_local!` | スレッドごとの状態（文書化すること！） |

## チェックリスト

- [ ] エクスポートする関数がグローバル状態にアクセスしていないか
- [ ] その状態は適切に同期されているか
- [ ] スレッド安全性の保証を文書化したか
- [ ] !Send/!Sync の型を FFI をまたいで公開していないか

## 関連ルール

- `ptr-01`: 生ポインタをスレッド間で共有しない
- `safety-05`: Send/Sync 実装の安全性

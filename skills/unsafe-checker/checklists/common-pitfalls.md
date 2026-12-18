# よくある unsafe の落とし穴と修正

頻出する unsafe のバグと、その直し方をまとめたリファレンス。

## 落とし穴 1: ローカル変数への dangling ポインタ

**バグ:**
```rust
fn bad() -> *const i32 {
    let x = 42;
    &x as *const i32  // 戻った時点で dangling になる！
}
```

**修正:**
```rust
fn good() -> Box<i32> {
    Box::new(42)  // ヒープ確保なので関数の終了後も生きる
}

// または値そのものを返す
fn better() -> i32 {
    42
}
```

## 落とし穴 2: CString のライフタイム

**バグ:**
```rust
fn bad() -> *const c_char {
    let s = CString::new("hello").unwrap();
    s.as_ptr()  // dangling！ CString は drop される
}
```

**修正:**
```rust
fn good(s: &CString) -> *const c_char {
    s.as_ptr()  // 呼び出し側が CString を生かし続ける
}

// または所有権を受け取る
fn also_good(s: CString) -> *const c_char {
    s.into_raw()  // 呼び出し側が CString::from_raw で解放しなければならない
}
```

## 落とし穴 3: 未初期化データに対する Vec の set_len

**バグ:**
```rust
fn bad() -> Vec<String> {
    let mut v = Vec::with_capacity(10);
    unsafe { v.set_len(10); }  // String が未初期化！
    v
}
```

**修正:**
```rust
fn good() -> Vec<String> {
    let mut v = Vec::with_capacity(10);
    for _ in 0..10 {
        v.push(String::new());
    }
    v
}

// または resize を使う
fn also_good() -> Vec<String> {
    let mut v = Vec::new();
    v.resize(10, String::new());
    v
}
```

## 落とし穴 4: packed フィールドへの参照

**バグ:**
```rust
#[repr(packed)]
struct Packed { a: u8, b: u32 }

fn bad(p: &Packed) -> &u32 {
    &p.b  // UB: アラインメント違反の参照！
}
```

**修正:**
```rust
fn good(p: &Packed) -> u32 {
    unsafe { std::ptr::addr_of!(p.b).read_unaligned() }
}
```

## 落とし穴 5: 生ポインタ経由の可変エイリアシング

**バグ:**
```rust
fn bad() {
    let mut x = 42;
    let ptr1 = &mut x as *mut i32;
    let ptr2 = &mut x as *mut i32;  // すでに ptr1 がある！
    unsafe {
        *ptr1 = 1;
        *ptr2 = 2;  // 可変ポインタがエイリアスしている！
    }
}
```

**修正:**
```rust
fn good() {
    let mut x = 42;
    let ptr = &mut x as *mut i32;
    unsafe {
        *ptr = 1;
        *ptr = 2;  // 同じポインタで順番にアクセスする
    }
}
```

## 落とし穴 6: サイズの違う型への transmute

**バグ:**
```rust
fn bad() {
    let x: u32 = 42;
    let y: u64 = unsafe { std::mem::transmute(x) };  // UB: サイズ不一致！
}
```

**修正:**
```rust
fn good() {
    let x: u32 = 42;
    let y: u64 = x as u64;  // 変換を使う
}
```

## 落とし穴 7: 無効な列挙型の判別値

**バグ:**
```rust
#[repr(u8)]
enum Status { A = 0, B = 1, C = 2 }

fn bad(raw: u8) -> Status {
    unsafe { std::mem::transmute(raw) }  // raw > 2 なら UB！
}
```

**修正:**
```rust
fn good(raw: u8) -> Option<Status> {
    match raw {
        0 => Some(Status::A),
        1 => Some(Status::B),
        2 => Some(Status::C),
        _ => None,
    }
}
```

## 落とし穴 8: FFI でのパニックのアンワインド

**バグ:**
```rust
#[no_mangle]
extern "C" fn callback(x: i32) -> i32 {
    if x < 0 {
        panic!("negative!");  // UB: FFI 境界を越えてアンワインドする！
    }
    x * 2
}
```

**修正:**
```rust
#[no_mangle]
extern "C" fn callback(x: i32) -> i32 {
    std::panic::catch_unwind(|| {
        if x < 0 {
            panic!("negative!");
        }
        x * 2
    }).unwrap_or(-1)  // パニック時はエラーコードを返す
}
```

## 落とし穴 9: Clone と into_raw による二重解放

**バグ:**
```rust
struct Handle(*mut c_void);

impl Clone for Handle {
    fn clone(&self) -> Self {
        Handle(self.0)  // 両方が同じポインタを「所有」してしまう！
    }
}

impl Drop for Handle {
    fn drop(&mut self) {
        unsafe { free(self.0); }  // 両方が drop されると二重解放！
    }
}
```

**修正:**
```rust
struct Handle(*mut c_void);

// Clone は実装しない。実装するなら適切な参照カウントを使う
impl Handle {
    fn clone_ptr(&self) -> *mut c_void {
        self.0  // 生ポインタを返すだけで、所有権は渡さない
    }
}
```

## 落とし穴 10: forget はデストラクタを実行しない

**バグ:**
```rust
fn bad() {
    let guard = lock.lock();
    std::mem::forget(guard);  // ロックが解放されない！
}
```

**修正:**
```rust
fn good() {
    let guard = lock.lock();
    // guard は自然に drop させる
    // または明示的に: drop(guard);
}
```

## クイックリファレンス表

| 落とし穴 | 検出方法 | 修正 |
|---------|-----------|-----|
| dangling ポインタ | Miri | ライフタイムを延ばすか、ヒープに確保する |
| 未初期化メモリの読み取り | Miri | MaybeUninit を正しく使う |
| アラインメント違反のアクセス | Miri, UBsan | read_unaligned、値でコピーする |
| データ競合 | TSan | アトミックまたは mutex を使う |
| 二重解放 | ASan | 所有権を慎重に追跡する |
| 無効な列挙型 | 手動レビュー | TryFrom を使う |
| FFI でのパニック | テスト | catch_unwind |
| 型の混同 | Miri | 型を正確に一致させる |

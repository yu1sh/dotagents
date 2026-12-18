---
id: ffi-15
original_id: P.UNS.FFI.15
level: P
impact: HIGH
---

# 堅牢でない外部の値を検証する

## 概要

外部ソース（FFI、ファイル、ネットワーク）から受け取ったデータは無効かもしれない。より厳しい不変条件を持つ Rust の型として使う前に検証する。

## 根拠

- 外部データは悪意のあるものや破損したものでありうる
- Rust の型には不変条件がある（例: str は有効な UTF-8 でなければならない）
- 無効なデータは未定義動作を引き起こす

## 悪い例

```rust
// DON'T: 外部データを信用する
extern "C" {
    fn get_status() -> u8;
}

#[derive(Debug)]
enum Status { Active = 0, Inactive = 1, Pending = 2 }

fn bad_convert() -> Status {
    let raw = unsafe { get_status() };
    // BAD: C が有効な enum の値を返すと仮定している
    unsafe { std::mem::transmute(raw) }  // raw > 2 なら UB
}

// DON'T: C からの文字列を信用する
fn bad_string(ptr: *const c_char) -> &str {
    let cstr = unsafe { CStr::from_ptr(ptr) };
    // BAD: 有効な UTF-8 であると仮定している
    cstr.to_str().unwrap()
}

// DON'T: サイズの値を信用する
fn bad_size(ptr: *const u8, len: usize) -> Vec<u8> {
    // BAD: len が巨大で OOM になるかもしれない
    // BAD: len が実際のデータを超えるかもしれない
    unsafe { std::slice::from_raw_parts(ptr, len) }.to_vec()
}
```

## 良い例

```rust
// DO: enum の値を検証する
#[derive(Debug, Clone, Copy)]
#[repr(u8)]
enum Status {
    Active = 0,
    Inactive = 1,
    Pending = 2,
}

impl TryFrom<u8> for Status {
    type Error = InvalidStatusError;

    fn try_from(value: u8) -> Result<Self, Self::Error> {
        match value {
            0 => Ok(Status::Active),
            1 => Ok(Status::Inactive),
            2 => Ok(Status::Pending),
            _ => Err(InvalidStatusError(value)),
        }
    }
}

fn good_convert() -> Result<Status, InvalidStatusError> {
    let raw = unsafe { get_status() };
    Status::try_from(raw)  // 無効な値ならエラーを返す
}

// DO: 無効な UTF-8 を扱う
fn good_string(ptr: *const c_char) -> Result<String, std::str::Utf8Error> {
    if ptr.is_null() {
        return Ok(String::new());
    }
    let cstr = unsafe { CStr::from_ptr(ptr) };
    cstr.to_str().map(|s| s.to_owned())
}

fn good_string_lossy(ptr: *const c_char) -> String {
    if ptr.is_null() {
        return String::new();
    }
    let cstr = unsafe { CStr::from_ptr(ptr) };
    cstr.to_string_lossy().into_owned()  // 無効な UTF-8 は置換される
}

// DO: サイズを検証する
const MAX_REASONABLE_SIZE: usize = 100 * 1024 * 1024;  // 100 MB

fn good_size(ptr: *const u8, len: usize) -> Result<Vec<u8>, ValidationError> {
    if ptr.is_null() {
        return Err(ValidationError::NullPointer);
    }
    if len > MAX_REASONABLE_SIZE {
        return Err(ValidationError::SizeTooLarge);
    }

    // ptr が len バイトの有効なデータを指していることは、依然として信頼するしかない
    // これは呼び出し側への要件として文書化する
    let slice = unsafe { std::slice::from_raw_parts(ptr, len) };
    Ok(slice.to_vec())
}

// DO: 安全な enum 変換には num_enum を使う
// use num_enum::TryFromPrimitive;
//
// #[derive(TryFromPrimitive)]
// #[repr(u8)]
// enum Status { Active = 0, Inactive = 1, Pending = 2 }
```

## 検証パターン

| 外部データ | 検証 |
|---------------|------------|
| enum の判別値 | 有効な値と照合する |
| 文字列 | UTF-8 を検査するか、lossy 変換を使う |
| サイズ/長さ | 上限と照合する |
| ポインタ | null を検査する |
| 真偽値 | 0/1 を明示的に検査するか、0 以外をすべて true として扱う |
| 浮動小数点数 | 問題になる場合は NaN と無限大を検査する |

## チェックリスト

- [ ] 外部の enum の値を検証しているか？
- [ ] 無効な UTF-8 の可能性を扱っているか？
- [ ] サイズを妥当な上限と照合しているか？
- [ ] transmute ではなく TryFrom を使っているか？

## 関連ルール

- `ffi-12`: 不変条件の仮定を文書化する
- `safety-02`: 安全性の不変条件を検証する

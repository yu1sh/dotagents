---
id: ffi-12
original_id: P.UNS.FFI.12
level: P
impact: MEDIUM
---

# C から渡されるパラメータの不変条件の仮定を文書化する

## 概要

C からパラメータを受け取るときは、どのような不変条件（非 null、アラインメント、有効性、ライフタイム）を仮定しているかを文書化し、可能な限りそれを検証する。

## 根拠

- C はコンパイル時に不変条件を強制しない
- Rust コード側で仮定を検証するか、文書化する必要がある
- 明確な文書がないと、FFI のバグのデバッグは難しい

## 悪い例

```rust
// DON'T: 文書化されていない仮定
extern "C" {
    fn get_data() -> *mut Data;
}

fn bad_use() -> &'static Data {
    let ptr = unsafe { get_data() };
    // 次を仮定している:
    // - ptr は非 null である（文書化されていない）
    // - ptr はアラインメントされている（検査していない）
    // - Data は有効である（検証していない）
    // - ライフタイムは 'static である（推測しているだけ）
    unsafe { &*ptr }
}

// DON'T: 関数シグネチャに現れない暗黙の仮定
#[no_mangle]
pub extern "C" fn process(data: *const Data, len: usize) {
    // data が null だったら？
    // len が間違っていたら？
    // data に無効な Data が含まれていたら？
    let slice = unsafe {
        std::slice::from_raw_parts(data, len)
    };
}
```

## 良い例

```rust
/// C ライブラリからデータを取得する。
///
/// # C から仮定する不変条件
///
/// - 成功時は非 null のポインタを返し、失敗時は null を返す
/// - 返されたポインタはライブラリの存続期間中有効である
/// - 返されたポインタは `Data` にアラインメントされている
/// - `Data` 構造体は完全に初期化されている
extern "C" {
    fn get_data() -> *mut Data;
}

fn documented_use() -> Option<&'static Data> {
    let ptr = unsafe { get_data() };

    // 検証できることは検証する
    if ptr.is_null() {
        return None;
    }

    // 検証できないことは文書化する
    // SAFETY:
    // - 非 null: 上で検査済み
    // - アラインメント: C ライブラリのドキュメントに記載されている
    // - 有効性: C ライブラリが初期化済みの Data を保証する
    // - ライフタイム: C ライブラリが static なライフタイムを保証する
    Some(unsafe { &*ptr })
}

/// C 呼び出し側から渡されたデータを処理する。
///
/// # パラメータ
///
/// - `data`: 非 null で `Data` にアラインメントされており、`len` 個の有効な `Data` を指していなければならない
/// - `len`: 要素数。`isize::MAX / size_of::<Data>()` を超えてはならない
///
/// # 戻り値
///
/// - 成功時は `0`
/// - `data` が null の場合は `-1`
/// - `len` が不正な場合は `-2`
///
/// # スレッド安全性
///
/// この関数はスレッドセーフである。呼び出し中、`data` 配列を変更してはならない。
#[no_mangle]
pub extern "C" fn process_documented(data: *const Data, len: usize) -> i32 {
    // 検査できる不変条件を検証する
    if data.is_null() {
        return -1;
    }

    if len > isize::MAX as usize / std::mem::size_of::<Data>() {
        return -2;
    }

    // SAFETY:
    // - 非 null: 上で検査済み
    // - アラインメント: 呼び出し側への文書化された要件
    // - len 個の要素に対して有効: 呼び出し側への文書化された要件
    // - 変更されない: 文書化されたスレッド安全性の要件
    let slice = unsafe { std::slice::from_raw_parts(data, len) };

    for item in slice {
        // 処理...
    }

    0
}
```

## ドキュメントのテンプレート

```rust
/// 簡単な説明。
///
/// # パラメータ
///
/// - `param`: 説明、制約（非 null、アラインメント済みなど）
///
/// # 仮定する不変条件
///
/// 次の不変条件は仮定しており、検証していない:
/// - 不変条件 1: 説明
/// - 不変条件 2: 説明
///
/// 次の不変条件は実行時に検証する:
/// - 検証項目 1: 検証方法
///
/// # Safety（unsafe fn の場合）
///
/// 呼び出し側は次を保証しなければならない:
/// - 要件 1
/// - 要件 2
///
/// # エラー
///
/// 次の場合にエラーコードを返す:
/// - 条件 1: エラーコード
```

## チェックリスト

- [ ] C のパラメータに関する仮定をすべて文書化したか？
- [ ] 実行時に検証できる不変条件はどれか？
- [ ] C の呼び出し側が守ると信頼するしかないものはどれか？
- [ ] エラー条件と戻り値を文書化したか？

## 関連ルール

- `safety-02`: 安全性の不変条件を検証する
- `safety-10`: 安全性の要件を文書化する

---
id: union-01
original_id: P.UNS.UNI.01
level: P
impact: HIGH
---

# C との相互運用以外では union を避ける

## 概要

`union` は C コードとの FFI にのみ使う。Rust だけのコードでは、明示的なタグを持つ `enum` を使う。

## 根拠

- union は読み取りに unsafe が必要（どのフィールドへのアクセスも unsafe）
- 誤ったフィールドを読みやすく、未定義動作（UB）を引き起こす
- enum は型安全で、コンパイラが有効なバリアントを追跡する
- union はデストラクタを正しく実行しない

## 悪い例

```rust
// DON'T: Rust だけのコードで領域の最適化のために union を使う
union IntOrFloat {
    i: i32,
    f: f32,
}

fn bad_usage() {
    let mut u = IntOrFloat { i: 42 };

    // BAD: 誤ったフィールドの読み取りは UB
    let f = unsafe { u.f };  // 最後に書き込んだフィールドが i なら UB
}

// DON'T: バリアント型に union を使う
union Variant {
    string: std::mem::ManuallyDrop<String>,
    number: i64,
}

// 問題点:
// 1. どのバリアントが有効かを手動で追跡しなければならない
// 2. String バリアントの drop を手動で呼ばなければならない
// 3. メモリリークや二重解放を起こしやすい
```

## 良い例

```rust
// DO: Rust ではバリアント型に enum を使う
enum Variant {
    String(String),
    Number(i64),
}

// コンパイラが有効なバリアントを追跡し、正しいデストラクタを実行する

// DO: union は C の FFI にのみ使う
#[repr(C)]
union CUnion {
    i: i32,
    f: f32,
}

// この union を使う C コードとやり取りする場合
extern "C" {
    fn c_function_returns_union() -> CUnion;
    fn c_function_takes_union(u: CUnion);
}

// DO: バリアントを明示的に追跡する安全な API でラップする
#[repr(C)]
pub struct SafeUnion {
    tag: u8,
    data: CUnion,
}

impl SafeUnion {
    pub fn as_int(&self) -> Option<i32> {
        if self.tag == 0 {
            // SAFETY: タグが整数バリアントが有効であることを示している
            Some(unsafe { self.data.i })
        } else {
            None
        }
    }
}
```

## union が適切な場合

1. **C の FFI**: 相互運用のために C の union のレイアウトに合わせる
2. **MaybeUninit**: 標準ライブラリは内部で union を使っている
3. **非常に低レベルの最適化**: プロファイリングと慎重な安全性分析を行った後に限る

## union の代替

| 用途 | union の代わりに | 使うもの |
|----------|-----------------|-----|
| バリアント型 | union + タグ | `enum` |
| 省略可能な値 | union + bool | `Option<T>` |
| 型のパンニング | union | `transmute` または `from_ne_bytes` |
| 未初期化メモリ | union | `MaybeUninit<T>` |

## チェックリスト

- [ ] これは C の FFI のためか？ そうでなければ enum を使う
- [ ] union が必要なら、有効なバリアントを追跡するタグがあるか？
- [ ] Drop を持つ型のデストラクタが正しく処理されているか？
- [ ] FFI 用の union に #[repr(C)] を付けているか？

## 関連ルール

- `union-02`: 異なるライフタイムをまたいで union のバリアントを使わない
- `ffi-13`: データレイアウトの一貫性を確保する

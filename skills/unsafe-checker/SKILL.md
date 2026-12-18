---
name: unsafe-checker
description: "重要: unsafe Rust コードのレビューと FFI に使う。トリガー: unsafe, raw pointer, FFI, extern, transmute, *mut, *const, union, #[repr(C)], libc, std::ffi, MaybeUninit, NonNull, SAFETY comment, soundness, undefined behavior, UB, safe wrapper, memory layout, bindgen, cbindgen, CString, CStr, 安全な抽象化, 生ポインタ, 外部関数インターフェース, メモリレイアウト, unsafe コード, FFI バインディング, 未定義動作, 健全性"
globs: ["**/*.rs"]
allowed-tools: ["Read", "Grep", "Glob"]
---

# Unsafe Rust チェッカー

## unsafe が妥当な場合

| ユースケース | 例 |
|----------|---------|
| FFI | C 関数の呼び出し |
| 低レベルの抽象化 | `Vec`、`Arc` の実装 |
| 性能 | 計測でボトルネックと判明し、安全な代替手段では遅すぎる場合 |

**妥当でない場合:** 理由を理解しないまま借用チェッカーを回避すること。

## 必須のドキュメント

```rust
// SAFETY: <これが安全である理由>
unsafe { ... }

/// # Safety
/// <呼び出し側の要件>
pub unsafe fn dangerous() { ... }
```

## クイックリファレンス

| 操作 | 安全性の要件 |
|-----------|---------------------|
| `*ptr` デリファレンス | 有効、アラインメント済み、初期化済み |
| `&*ptr` | 上記に加え、エイリアシング違反がないこと |
| `transmute` | 同じサイズ、有効なビットパターン |
| `extern "C"` | 正しいシグネチャと ABI |
| `static mut` | 同期が保証されていること |
| `impl Send/Sync` | 実際にスレッド安全であること |

## よくあるエラー

| エラー | 修正 |
|-------|-----|
| ヌルポインタのデリファレンス | デリファレンス前にヌルを確認する |
| 解放後使用 | ライフタイムの有効性を保証する |
| データ競合 | 適切な同期を追加する |
| アラインメント違反 | `#[repr(C)]` を使い、アラインメントを確認する |
| 無効なビットパターン | `MaybeUninit` を使う |
| SAFETY コメントの欠落 | `// SAFETY:` を追加する |

## 非推奨 → より良い方法

| 非推奨 | 代わりに使うもの |
|------------|-------------|
| `mem::uninitialized()` | `MaybeUninit<T>` |
| 参照に対する `mem::zeroed()` | `MaybeUninit<T>` |
| 生ポインタ演算 | `NonNull<T>`、`ptr::add` |
| `CString::new().unwrap().as_ptr()` | 先に `CString` を保持する |
| `static mut` | `AtomicT` または `Mutex` |
| 手書きの extern | `bindgen` |

## FFI crate

| 方向 | crate |
|-----------|-------|
| C → Rust | bindgen |
| Rust → C | cbindgen |
| Python | PyO3 |
| Node.js | napi-rs |

Claude は unsafe Rust を知っている。SAFETY コメントと健全性に集中すること。

# Unsafe Checker - クイックリファレンス

**rules/ から自動生成**

## セクション別ルール一覧

### 一般原則（3 ルール）
| ID | Level | Title |
|----|-------|-------|
| general-01 | P | コンパイラの安全性チェックを回避するために unsafe を乱用しない |
| general-02 | P | 性能のためだけに unsafe を盲目的に使わない |
| general-03 | G | "Unsafe" という名前の型・メソッドにエイリアスを作らない |

### 安全な抽象化（11 ルール）
| ID | Level | Title |
|----|-------|-------|
| safety-01 | P | パニックに起因するメモリ安全性の問題に注意する |
| safety-02 | P | unsafe コードの作者は安全性の不変条件を検証しなければならない |
| safety-03 | P | 未初期化メモリを公開 API に露出させない |
| safety-04 | P | パニック安全性の問題による二重解放を避ける |
| safety-05 | P | auto trait を手動実装するときは安全性を考慮する |
| safety-06 | P | 生ポインタを公開 API に露出させない |
| safety-07 | P | 安全なメソッドと並べて、性能のための unsafe 版も提供する |
| safety-08 | P | 不変パラメータから可変参照を返すのは誤り |
| safety-09 | P | すべての unsafe ブロックの前に SAFETY コメントを付ける |
| safety-10 | G | 公開 unsafe 関数のドキュメントに Safety セクションを付ける |
| safety-11 | G | unsafe 関数では debug_assert! ではなく assert! を使う |

### 生ポインタ（6 ルール）
| ID | Level | Title |
|----|-------|-------|
| ptr-01 | P | 生ポインタをスレッド間で共有しない |
| ptr-02 | P | *mut T よりも NonNull<T> を優先する |
| ptr-03 | P | 変性と所有権の表現に PhantomData<T> を使う |
| ptr-04 | G | アラインメントの異なる型にキャストしたポインタをデリファレンスしない |
| ptr-05 | G | 不変ポインタを手動で可変ポインタに変換しない |
| ptr-06 | G | ポインタのキャストには `as` よりも pointer::cast を優先する |

### Union（2 ルール）
| ID | Level | Title |
|----|-------|-------|
| union-01 | P | C との相互運用以外では union を避ける |
| union-02 | P | 異なるライフタイムにまたがって union のバリアントを使わない |

### メモリレイアウト（6 ルール）
| ID | Level | Title |
|----|-------|-------|
| mem-01 | P | 構造体・タプル・列挙型に適切なデータレイアウトを選ぶ |
| mem-02 | P | 他のプロセスのメモリ変数を変更しない |
| mem-03 | P | String/Vec に他のプロセスのメモリを自動 drop させない |
| mem-04 | P | C API やシステムコールはリエントラント版を優先する |
| mem-05 | P | ビットフィールドにはサードパーティ crate を使う |
| mem-06 | G | 未初期化メモリには MaybeUninit<T> を使う |

### FFI（18 ルール）
| ID | Level | Title |
|----|-------|-------|
| ffi-01 | P | 文字列を C に直接渡すのを避ける |
| ffi-02 | P | std::ffi の型のドキュメントを注意深く読む |
| ffi-03 | P | ラップした C ポインタに Drop を実装する |
| ffi-04 | P | FFI 境界を越えるときのパニックを処理する |
| ffi-05 | P | std または libc の移植可能な型エイリアスを使う |
| ffi-06 | P | C ABI の文字列互換性を確保する |
| ffi-07 | P | 外部コードに渡す型に Drop を実装しない |
| ffi-08 | P | FFI でエラーを適切に処理する |
| ffi-09 | P | 安全なラッパーでは生ポインタではなく参照を使う |
| ffi-10 | P | エクスポートする関数はスレッド安全でなければならない |
| ffi-11 | P | repr(packed) のフィールド参照に注意する |
| ffi-12 | P | C のパラメータに対する不変条件の仮定を文書化する |
| ffi-13 | P | カスタム型のデータレイアウトの一貫性を確保する |
| ffi-14 | P | FFI で使う型は安定したレイアウトを持たせる |
| ffi-15 | P | 堅牢でない外部の値を検証する |
| ffi-16 | P | C に渡すクロージャではデータとコードを分離する |
| ffi-17 | P | c_void ではなく不透明型を使う |
| ffi-18 | P | トレイトオブジェクトを C に渡すのを避ける |

### I/O 安全性（1 ルール）
| ID | Level | Title |
|----|-------|-------|
| io-01 | P | 生ハンドルを使うときは I/O 安全性を確保する |

## Clippy lint 対応表

| Clippy Lint | Rule | Category |
|-------------|------|----------|
| `undocumented_unsafe_blocks` | safety-09 | SAFETY コメント |
| `missing_safety_doc` | safety-10 | 安全性ドキュメント |
| `panic_in_result_fn` | safety-01, ffi-04 | パニック安全性 |
| `non_send_fields_in_send_ty` | safety-05 | Send/Sync |
| `uninit_assumed_init` | safety-03 | 初期化 |
| `uninit_vec` | mem-06 | 初期化 |
| `mut_from_ref` | safety-08 | エイリアシング |
| `cast_ptr_alignment` | ptr-04 | アラインメント |
| `cast_ref_to_mut` | ptr-05 | エイリアシング |
| `ptr_as_ptr` | ptr-06 | ポインタのキャスト |
| `unaligned_references` | ffi-11 | packed 構造体 |
| `debug_assert_with_mut_call` | safety-11 | アサーション |

## 簡易判断ツリー

```
unsafe コードを書くか？
    │
    ├─ C との FFI か？
    │   └─ ffi-* ルールを参照
    │
    ├─ 生ポインタか？
    │   └─ ptr-* ルールを参照
    │
    ├─ Send/Sync を手動実装するか？
    │   └─ safety-05 を参照
    │
    ├─ MaybeUninit／未初期化メモリか？
    │   └─ safety-03, mem-06 を参照
    │
    └─ 性能最適化か？
        └─ general-02, safety-07 を参照
```

## 必須チェックリスト

unsafe ブロックを書く前に毎回確認する。
- [ ] SAFETY コメントがある
- [ ] 不変条件が文書化されている
- [ ] ポインタの有効性を確認した
- [ ] エイリアシングのルールを守っている
- [ ] パニック安全性を考慮した
- [ ] Miri でテストした

## リソース

- `checklists/before-unsafe.md` - 書く前のチェックリスト
- `checklists/review-unsafe.md` - コードレビュー用チェックリスト
- `checklists/common-pitfalls.md` - よくあるバグと修正
- `examples/safe-abstraction.md` - 安全なラッパーのパターン
- `examples/ffi-patterns.md` - FFI のベストプラクティス

# Clippy Lint → 規則の対応

| Clippy Lint | カテゴリ | 修正 |
|-------------|----------|-----|
| `unwrap_used` | エラー | `?` または `expect()` を使う |
| `needless_clone` | パフォーマンス | 参照を使う |
| `await_holding_lock` | 非同期 | await の前にガードをスコープで閉じる |
| `linkedlist` | パフォーマンス | Vec/VecDeque を使う |
| `wildcard_imports` | スタイル | 明示的にインポートする |
| `missing_safety_doc` | 安全性 | `# Safety` ドキュメントを追加する |
| `undocumented_unsafe_blocks` | 安全性 | `// SAFETY:` を追加する |
| `transmute_ptr_to_ptr` | 安全性 | `pointer::cast()` を使う |
| `large_stack_arrays` | メモリ | Vec または Box を使う |
| `too_many_arguments` | 設計 | 構造体の引数にまとめる |

unsafe 関連の lint は `unsafe-checker` スキルを参照。

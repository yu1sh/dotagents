# ルールテンプレート

unsafe-checker のすべてのルールにこのテンプレートを使う。

---

```markdown
---
id: {prefix}-{number}
original_id: P.UNS.XXX.YY or G.UNS.XXX.YY
level: P|G
impact: CRITICAL|HIGH|MEDIUM
clippy: <clippy_lint_name> (該当する場合)
---

# {ルールタイトル}

## 概要

このルールが要求することを 1 文で説明する。

## 根拠

このルールが安全性・健全性にとって重要な理由。

## 悪い例

```rust
// DON'T: アンチパターンの説明
<ルールに違反するコード>
```

## 良い例

```rust
// DO: 正しいパターンの説明
<ルールに従うコード>
```

## よくある違反

1. 違反パターン 1
2. 違反パターン 2

## チェックリスト

- [ ] チェック項目 1
- [ ] チェック項目 2

## 関連ルール

- `{other-rule-id}`: 簡単な説明
```

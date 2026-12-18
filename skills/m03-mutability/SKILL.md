---
name: m03-mutability
description: "重要: 可変性の問題に使う。トリガー: E0596, E0499, E0502, cannot borrow as mutable, already borrowed as immutable, mut, &mut, interior mutability, Cell, RefCell, Mutex, RwLock, 可変性, 内部可変性, 借用衝突"
user-invocable: false
---

# 可変性

> **レイヤー 1: 言語の仕組み**

## 核心の問い

**このデータはなぜ変更される必要があり、誰が変更できるのか。**

内部可変性を加える前に、次を押さえる。
- 変更は本質的に必要か、それとも偶発的な複雑さか
- 変更を誰が制御すべきか
- 変更のパターンは安全か

---

## エラー → 設計上の問い

| エラー | こう言うだけでは不十分 | 代わりにこう問う |
|-------|----------------|-------------|
| E0596 | 「mut を付ける」 | 本当に可変であるべきか |
| E0499 | 「借用を分割する」 | データ構造は適切か |
| E0502 | 「スコープを分ける」 | なぜ両方の借用が必要なのか |
| RefCell のパニック | 「try_borrow を使う」 | 実行時チェックは適切か |

---

## 思考プロンプト

可変性を加える前に:

1. **変更は必要か**
   - 変換で済むかもしれない → 新しい値を返す
   - ビルダーで済むかもしれない → 不変のまま構築する

2. **誰が変更を制御するか**
   - 外部の呼び出し側 → `&mut T`
   - 内部のロジック → 内部可変性
   - 並行アクセス → 同期された可変性

3. **スレッドの文脈は何か**
   - シングルスレッド → Cell/RefCell
   - マルチスレッド → Mutex/RwLock/Atomic

---

## 上位へたどる ↑

可変性の衝突が解消しないとき:

```
E0499/E0502 (borrow conflicts)
    ↑ Ask: Is the data structure designed correctly?
    ↑ Check: m09-domain (should data be split?)
    ↑ Check: m07-concurrency (is async involved?)
```

| 解消しないエラー | たどる先 | 問い |
|-----------------|----------|----------|
| 借用衝突が繰り返し起きる | m09-domain | データを再構成すべきか |
| 非同期での RefCell | m07-concurrency | Send/Sync が必要か |
| Mutex のデッドロック | m07-concurrency | ロックの設計は適切か |

---

## 下位へたどる ↓

設計から実装へ。

```
"Need mutable access from &self"
    ↓ T: Copy → Cell<T>
    ↓ T: !Copy → RefCell<T>

"Need thread-safe mutation"
    ↓ Simple counters → AtomicXxx
    ↓ Complex data → Mutex<T> or RwLock<T>

"Need shared mutable state"
    ↓ Single-thread: Rc<RefCell<T>>
    ↓ Multi-thread: Arc<Mutex<T>>
```

---

## 借用ルール

```
At any time, you can have EITHER:
├─ Multiple &T (immutable borrows)
└─ OR one &mut T (mutable borrow)

Never both simultaneously.
```

## クイックリファレンス

| パターン | スレッド安全 | 実行時コスト | 使う場面 |
|---------|-------------|--------------|----------|
| `&mut T` | 該当なし | ゼロ | 排他的な可変アクセス |
| `Cell<T>` | No | ゼロ | Copy 型で、参照が不要な場合 |
| `RefCell<T>` | No | 実行時チェック | 非 Copy で、実行時の借用が必要な場合 |
| `Mutex<T>` | Yes | ロック競合 | スレッド安全な変更 |
| `RwLock<T>` | Yes | ロック競合 | 読み手が多く、書き手が少ない場合 |
| `Atomic*` | Yes | 最小 | 単純な型（bool, usize） |

## エラーコード一覧

| エラー | 原因 | 手早い修正 |
|-------|-------|-----------|
| E0596 | 不変のものを可変として借用している | `mut` を付けるか、設計を見直す |
| E0499 | 可変借用が複数ある | コードの流れを組み直す |
| E0502 | & が存在する間に &mut を取っている | 借用のスコープを分ける |

---

## 内部可変性の選択

| シナリオ | 選ぶもの |
|----------|--------|
| T: Copy、シングルスレッド | `Cell<T>` |
| T: !Copy、シングルスレッド | `RefCell<T>` |
| T: Copy、マルチスレッド | `AtomicXxx` |
| T: !Copy、マルチスレッド | `Mutex<T>` または `RwLock<T>` |
| 読み取りが多い、マルチスレッド | `RwLock<T>` |
| 単純なフラグ/カウンタ | `AtomicBool`, `AtomicUsize` |

---

## アンチパターン

| アンチパターン | なぜ悪いか | より良い方法 |
|--------------|---------|--------|
| どこでも RefCell | 実行時パニック | 所有権を明確に設計する |
| シングルスレッドで Mutex | 不要なオーバーヘッド | RefCell |
| RefCell のパニックを無視する | デバッグが難しい | 対処するか、構造を見直す |
| ホットループ内でのロック | 性能を大きく損なう | 操作をまとめる |

---

## 関連スキル

| 場面 | 参照 |
|------|-----|
| スマートポインタの選択 | m02-resource |
| スレッド安全性 | m07-concurrency |
| データ構造の設計 | m09-domain |
| アンチパターン | m15-anti-pattern |

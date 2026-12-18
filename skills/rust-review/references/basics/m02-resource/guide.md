---
name: m02-resource
description: "重要: スマートポインタとリソース管理に使う。トリガー: Box, Rc, Arc, Weak, RefCell, Cell, smart pointer, heap allocation, reference counting, RAII, Drop, should I use Box or Rc, when to use Arc vs Rc, スマートポインタ, 参照カウント, ヒープ確保"
user-invocable: false
---

# リソース管理

> **レイヤー 1: 言語の仕組み**

## 核心の問い

**このリソースにはどのような所有権（ownership）パターンが必要か。**

スマートポインタを選ぶ前に、次を押さえる。
- 所有権は単独か、共有か
- アクセスはシングルスレッドか、マルチスレッドか
- 循環が生じる可能性はあるか

---

## エラー → 設計上の問い

| エラー | こう言うだけでは不十分 | 代わりにこう問う |
|-------|----------------|-------------|
| 「ヒープ確保が必要」 | 「Box を使う」 | なぜスタックに置けないのか |
| Rc のメモリリーク | 「Weak を使う」 | 設計上、その循環は必要か |
| RefCell のパニック | 「try_borrow を使う」 | 実行時チェックは適切な方法か |
| Arc のオーバーヘッドへの不満 | 「受け入れる」 | マルチスレッドのアクセスは本当に必要か |

---

## 思考プロンプト

スマートポインタを選ぶ前に:

1. **所有権モデルは何か**
   - 単独の所有者 → Box または所有された値
   - 共有所有権 → Rc/Arc
   - 弱い参照 → Weak

2. **スレッドの文脈は何か**
   - シングルスレッド → Rc, Cell, RefCell
   - マルチスレッド → Arc, Mutex, RwLock

3. **循環はあるか**
   - ある → どちらか一方向を Weak にする
   - ない → 通常の Rc/Arc で問題ない

---

## 上位へたどる ↑

ポインタの選択が定まらないときは、設計までたどる。

```
"Should I use Arc or Rc?"
    ↑ Ask: Is this data shared across threads?
    ↑ Check: m07-concurrency (thread model)
    ↑ Check: domain-* (performance constraints)
```

| 状況 | たどる先 | 問い |
|-----------|----------|----------|
| Rc と Arc の迷い | m07-concurrency | 並行性モデルは何か |
| RefCell のパニック | m03-mutability | ここで内部可変性は適切か |
| メモリリーク | m12-lifecycle | クリーンアップはどこで行うべきか |

---

## 下位へたどる ↓

設計から実装へ。

```
"Need single-owner heap data"
    ↓ Use: Box<T>

"Need shared immutable data (single-thread)"
    ↓ Use: Rc<T>

"Need shared immutable data (multi-thread)"
    ↓ Use: Arc<T>

"Need to break reference cycle"
    ↓ Use: Weak<T>

"Need shared mutable data"
    ↓ Single-thread: Rc<RefCell<T>>
    ↓ Multi-thread: Arc<Mutex<T>> or Arc<RwLock<T>>
```

---

## クイックリファレンス

| 型 | 所有権 | スレッド安全 | 使う場面 |
|------|-----------|-------------|----------|
| `Box<T>` | 単独 | Yes | ヒープ確保、再帰型 |
| `Rc<T>` | 共有 | No | シングルスレッドの共有所有権 |
| `Arc<T>` | 共有 | Yes | マルチスレッドの共有所有権 |
| `Weak<T>` | 弱い参照 | Rc/Arc と同じ | 参照循環を断つ |
| `Cell<T>` | 単独 | No | 内部可変性（Copy 型） |
| `RefCell<T>` | 単独 | No | 内部可変性（実行時チェック） |

## 判断フローチャート

```
Need heap allocation?
├─ Yes → Single owner?
│        ├─ Yes → Box<T>
│        └─ No → Multi-thread?
│                ├─ Yes → Arc<T>
│                └─ No → Rc<T>
└─ No → Stack allocation (default)

Have reference cycles?
├─ Yes → Use Weak for one direction
└─ No → Regular Rc/Arc

Need interior mutability?
├─ Yes → Thread-safe needed?
│        ├─ Yes → Mutex<T> or RwLock<T>
│        └─ No → T: Copy? → Cell<T> : RefCell<T>
└─ No → Use &mut T
```

---

## よくあるエラー

| 問題 | 原因 | 修正 |
|---------|-------|-----|
| Rc の循環リーク | 相互の強い参照 | 一方向を Weak にする |
| RefCell のパニック | 実行時の借用衝突 | try_borrow を使うか、構造を見直す |
| Arc のオーバーヘッド | ホットパスでのアトミック操作 | シングルスレッドなら Rc を検討する |
| 不要な Box | データがスタックに収まる | Box を外す |

---

## アンチパターン

| アンチパターン | なぜ悪いか | より良い方法 |
|--------------|---------|--------|
| どこでも Arc | 不要なアトミックのオーバーヘッド | シングルスレッドには Rc を使う |
| どこでも RefCell | 実行時パニック | 所有権を明確に設計する |
| 小さな型に Box | 不要な確保 | スタックに確保する |
| 循環で Weak を無視する | メモリリーク | 親子関係を Weak で設計する |

---

## 関連スキル

| 場面 | 参照 |
|------|-----|
| 所有権エラー | m01-ownership |
| 内部可変性の詳細 | m03-mutability |
| マルチスレッドの文脈 | m07-concurrency |
| リソースのライフサイクル | m12-lifecycle |

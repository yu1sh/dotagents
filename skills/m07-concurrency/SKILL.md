---
name: m07-concurrency
description: "重要: 並行性/非同期に使う。トリガー: E0277 Send Sync, cannot be sent between threads, thread, spawn, channel, mpsc, Mutex, RwLock, Atomic, async, await, Future, tokio, deadlock, race condition, 並行性, スレッド, 非同期, デッドロック"
user-invocable: false
---

# 並行性

> **レイヤー 1: 言語の仕組み**

## 核心の問い

**これは CPU バウンドか I/O バウンドか。共有のモデルは何か。**

並行性のプリミティブを選ぶ前に:
- ワークロードの種類は何か
- どのデータを共有する必要があるか
- スレッド安全性の要件は何か

---

## エラー → 設計上の問い

| エラー | こう言うだけでは不十分 | 代わりにこう問う |
|-------|----------------|-------------|
| E0277 Send | 「Send 境界を追加する」 | この型はスレッドをまたぐべきか |
| E0277 Sync | 「Mutex で包む」 | 共有アクセスは本当に必要か |
| Future が Send でない | 「spawn_local を使う」 | 非同期は適切な選択か |
| デッドロック | 「ロックの順序を入れ替える」 | ロックの設計は正しいか |

---

## 思考プロンプト

並行性を加える前に:

1. **ワークロードは何か**
   - CPU バウンド → スレッド（std::thread, rayon）
   - I/O バウンド → 非同期（tokio, async-std）
   - 混在 → ハイブリッド

2. **共有のモデルは何か**
   - 共有しない → メッセージパッシング（チャネル）
   - 不変の共有 → Arc<T>
   - 可変の共有 → Arc<Mutex<T>> または Arc<RwLock<T>>

3. **Send/Sync の要件は何か**
   - スレッドをまたぐ所有権 → Send
   - スレッドをまたぐ参照 → Sync
   - シングルスレッドの非同期 → spawn_local

---

## 上位へたどる ↑（必須）

**重要**: エラーを直すだけで済ませない。上位へたどり、ドメインの制約を見つけること。

### ドメイン検出表

| 文脈キーワード | 読み込むドメインスキル | 主な制約 |
|-----------------|-------------------|----------------|
| Web API, HTTP, axum, actix, handler | **domain-web** | ハンドラは任意のスレッドで動く |
| 取引, 決済, trading, payment | **domain-fintech** | 監査 + スレッド安全性 |
| gRPC, kubernetes, microservice | **domain-cloud-native** | 分散トレーシング |
| CLI, terminal, clap | **domain-cli** | たいていはシングルスレッドで足りる |

### 例: Web API + Rc のエラー

```
"Rc cannot be sent between threads" in Web API context
    ↑ DETECT: "Web API" → Load domain-web
    ↑ FIND: domain-web says "Shared state must be thread-safe"
    ↑ FIND: domain-web says "Rc in state" is Common Mistake
    ↓ DESIGN: Use Arc<T> with State extractor
    ↓ IMPL: axum::extract::State<Arc<AppConfig>>
```

### 汎用のたどり方

```
"Send not satisfied for my type"
    ↑ Ask: What domain is this? Load domain-* skill
    ↑ Ask: Does this type need to cross thread boundaries?
    ↑ Check: m09-domain (is the data model correct?)
```

| 状況 | たどる先 | 問い |
|-----------|----------|----------|
| Web での Send/Sync | **domain-web** | 状態管理のパターンは何か |
| CLI での Send/Sync | **domain-cli** | マルチスレッドは本当に必要か |
| Mutex かチャネルか | m09-domain | 共有状態か、メッセージパッシングか |
| 非同期かスレッドか | m10-performance | ワークロードの特性は何か |

---

## 下位へたどる ↓

設計から実装へ。

```
"Need parallelism for CPU work"
    ↓ Use: std::thread or rayon

"Need concurrency for I/O"
    ↓ Use: async/await with tokio

"Need to share immutable data across threads"
    ↓ Use: Arc<T>

"Need to share mutable data across threads"
    ↓ Use: Arc<Mutex<T>> or Arc<RwLock<T>>
    ↓ Or: channels for message passing

"Need simple atomic operations"
    ↓ Use: AtomicBool, AtomicUsize, etc.
```

---

## Send/Sync マーカー

| マーカー | 意味 | 例 |
|--------|---------|---------|
| `Send` | スレッド間で所有権を移せる | ほとんどの型 |
| `Sync` | スレッド間で参照を共有できる | `Arc<T>` |
| `!Send` | 1 つのスレッドに留まる必要がある | `Rc<T>` |
| `!Sync` | スレッド間で参照を共有できない | `RefCell<T>` |

## クイックリファレンス

| パターン | スレッド安全 | ブロッキング | 使う場面 |
|---------|-------------|----------|----------|
| `std::thread` | Yes | Yes | CPU バウンドの並列処理 |
| `async/await` | Yes | No | I/O バウンドの並行処理 |
| `Mutex<T>` | Yes | Yes | 共有される可変状態 |
| `RwLock<T>` | Yes | Yes | 読み取りが多い共有状態 |
| `mpsc::channel` | Yes | 任意 | メッセージパッシング |
| `Arc<Mutex<T>>` | Yes | Yes | スレッド間で共有される可変データ |

## 判断フローチャート

```
What type of work?
├─ CPU-bound → std::thread or rayon
├─ I/O-bound → async/await
└─ Mixed → hybrid (spawn_blocking)

Need to share data?
├─ No → message passing (channels)
├─ Immutable → Arc<T>
└─ Mutable →
   ├─ Read-heavy → Arc<RwLock<T>>
   └─ Write-heavy → Arc<Mutex<T>>
   └─ Simple counter → AtomicUsize

Async context?
├─ Type is Send → tokio::spawn
├─ Type is !Send → spawn_local
└─ Blocking code → spawn_blocking
```

---

## よくあるエラー

| エラー | 原因 | 修正 |
|-------|-------|-----|
| E0277 `Send` を満たさない | 非同期内に Send でない型がある | Arc か spawn_local を使う |
| E0277 `Sync` を満たさない | Sync でない型を共有している | Mutex で包む |
| デッドロック | ロックの順序 | ロックの順序を一貫させる |
| `future is not Send` | await をまたいで Send でない型が生きている | await の前にドロップする |
| await をまたぐ `MutexGuard` | 中断中もガードを保持している | ガードのスコープを適切に区切る |

---

## アンチパターン

| アンチパターン | なぜ悪いか | より良い方法 |
|--------------|---------|--------|
| どこでも Arc<Mutex<T>> | 競合と複雑さ | メッセージパッシング |
| 非同期内の thread::sleep | エグゼキュータをブロックする | tokio::time::sleep |
| await をまたいでロックを保持する | 他のタスクをブロックする | ロックのスコープを狭くする |
| デッドロックのリスクを無視する | デバッグが難しい | ロックの順序、try_lock |

---

## 非同期特有のパターン

### await をまたいで MutexGuard を保持しない

```rust
// Bad: await をまたいでガードを保持している
let guard = mutex.lock().await;
do_async().await;  // ガードがまだ保持されている

// Good: ロックのスコープを区切る
{
    let guard = mutex.lock().await;
    // ガードを使う
}  // ガードがドロップされる
do_async().await;
```

### 非同期内の Send でない型

```rust
// Rc は !Send なので、spawn されたタスクで await をまたげない
// 選択肢 1: 代わりに Arc を使う
// 選択肢 2: spawn_local を使う（シングルスレッドのランタイム）
// 選択肢 3: .await の前に Rc がドロップされるようにする
```

---

## 関連スキル

| 場面 | 参照 |
|------|-----|
| スマートポインタの選択 | [m02-resource](../rust-review/references/basics/m02-resource/guide.md) |
| 内部可変性 | [m03-mutability](../rust-review/references/basics/m03-mutability/guide.md) |
| 性能チューニング | m10-performance |
| ドメインごとの並行性の要件 | domain-* |

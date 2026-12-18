---
name: domain-embedded
description: "組み込み/no_std の Rust を開発するときに使う。キーワード: embedded, no_std, microcontroller, MCU, ARM, RISC-V, bare metal, firmware, HAL, PAC, RTIC, embassy, interrupt, DMA, peripheral, GPIO, SPI, I2C, UART, embedded-hal, cortex-m, esp32, stm32, nrf, 組み込み, マイコン, ファームウェア, ベアメタル"
globs: ["**/Cargo.toml", "**/.cargo/config.toml"]
user-invocable: false
---

## プロジェクトコンテキスト（自動注入）

**ターゲット設定:**
!`cat .cargo/config.toml 2>/dev/null || echo "No .cargo/config.toml found"`

---

# 組み込みドメイン

> **レイヤー 3: ドメイン制約**

## ドメイン制約 → 設計への含意

| ドメインの規則 | 設計上の制約 | Rust での含意 |
|-------------|-------------------|------------------|
| ヒープなし | スタック割り当て | heapless、Box/Vec は使わない |
| std なし | core のみ | #![no_std] |
| リアルタイム | 予測可能なタイミング | 動的割り当てをしない |
| リソースが限られる | 最小限のメモリ | 静的バッファ |
| ハードウェアの安全性 | 安全なペリフェラルアクセス | HAL + 所有権 |
| 割り込み安全 | ISR 内でブロックしない | アトミック、クリティカルセクション |

---

## 重要な制約

### 動的割り当てをしない

```
RULE: ヒープは使えない（アロケータがない）
WHY: 決定的なメモリ使用、OOM がない
RUST: heapless::Vec<T, N>、配列
```

### 割り込み安全性

```
RULE: 共有状態は割り込み安全でなければならない
WHY: ISR はいつでもプリエンプトしうる
RUST: Mutex<RefCell<T>> + クリティカルセクション
```

### ハードウェアの所有権

```
RULE: ペリフェラルの所有権を明確にする
WHY: 競合するアクセスを防ぐ
RUST: HAL が所有権を取る、シングルトン
```

---

## 下位への追跡 ↓

制約から設計（レイヤー 2）へ:

```
"no_std に対応したデータ構造が必要"
    ↓ m02-resource: heapless のコレクション
    ↓ 静的なサイズ指定: heapless::Vec<T, N>

"割り込み安全な状態が必要"
    ↓ m03-mutability: Mutex<RefCell<Option<T>>>
    ↓ m07-concurrency: クリティカルセクション

"ペリフェラルの所有権が必要"
    ↓ m01-ownership: シングルトンパターン
    ↓ m12-lifecycle: ハードウェアの RAII
```

---

## レイヤースタック

| レイヤー | 例 | 目的 |
|-------|----------|---------|
| PAC | stm32f4, esp32c3 | レジスタアクセス |
| HAL | stm32f4xx-hal | ハードウェア抽象化 |
| フレームワーク | RTIC, Embassy | 並行性 |
| トレイト | embedded-hal | 移植可能なドライバ |

## フレームワークの比較

| フレームワーク | スタイル | 向いている用途 |
|-----------|-------|----------|
| RTIC | 優先度ベース | 割り込み駆動のアプリ |
| Embassy | 非同期 | 複雑な状態機械 |
| ベアメタル | 手動 | 単純なアプリ |

## 主要な crate

| 目的 | crate |
|---------|-------|
| ランタイム（ARM） | cortex-m-rt |
| パニックハンドラ | panic-halt, panic-probe |
| コレクション | heapless |
| HAL トレイト | embedded-hal |
| ロギング | defmt |
| フラッシュ/デバッグ | probe-run |

## 設計パターン

| パターン | 目的 | 実装 |
|---------|---------|----------------|
| no_std のセットアップ | ベアメタル | `#![no_std]` + `#![no_main]` |
| エントリポイント | 起動 | `#[entry]` または embassy |
| 静的な状態 | ISR からのアクセス | `Mutex<RefCell<Option<T>>>` |
| 固定バッファ | ヒープなし | `heapless::Vec<T, N>` |

## コードパターン: 静的なペリフェラル

```rust
#![no_std]
#![no_main]

use cortex_m::interrupt::{self, Mutex};
use core::cell::RefCell;

static LED: Mutex<RefCell<Option<Led>>> = Mutex::new(RefCell::new(None));

#[entry]
fn main() -> ! {
    let dp = pac::Peripherals::take().unwrap();
    let led = Led::new(dp.GPIOA);

    interrupt::free(|cs| {
        LED.borrow(cs).replace(Some(led));
    });

    loop {
        interrupt::free(|cs| {
            if let Some(led) = LED.borrow(cs).borrow_mut().as_mut() {
                led.toggle();
            }
        });
    }
}
```

---

## よくある間違い

| 間違い | ドメイン違反 | 修正 |
|---------|-----------------|-----|
| Vec を使う | ヒープ割り当て | heapless::Vec |
| クリティカルセクションがない | ISR との競合 | Mutex + interrupt::free |
| ISR 内でブロックする | 割り込みの取りこぼし | メインループに委ねる |
| 安全でないペリフェラルアクセス | ハードウェアの競合 | HAL による所有権 |

---

## レイヤー 1 への追跡

| 制約 | レイヤー 2 のパターン | レイヤー 1 の実装 |
|------------|-----------------|------------------------|
| ヒープなし | 静的なコレクション | heapless::Vec<T, N> |
| ISR の安全性 | クリティカルセクション | Mutex<RefCell<T>> |
| ハードウェアの所有権 | シングルトン | take().unwrap() |
| no_std | core のみ | #![no_std], #![no_main] |

---

## 関連スキル

| 状況 | 参照先 |
|------|-----|
| 静的メモリ | [m02-resource](../rust-review/references/basics/m02-resource/guide.md) |
| 内部可変性 | [m03-mutability](../rust-review/references/basics/m03-mutability/guide.md) |
| 割り込みのパターン | m07-concurrency |
| ハードウェア向けの unsafe | unsafe-checker |

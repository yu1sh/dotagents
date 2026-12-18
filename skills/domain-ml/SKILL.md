---
name: domain-ml
description: "Rust で ML/AI アプリを作るときに使う。キーワード: machine learning, ML, AI, tensor, model, inference, neural network, deep learning, training, prediction, ndarray, tch-rs, burn, candle, 機械学習, 人工知能, モデル推論"
user-invocable: false
---

# 機械学習ドメイン

> **レイヤー 3: ドメイン制約**

## ドメイン制約 → 設計への含意

| ドメインの規則 | 設計上の制約 | Rust での含意 |
|-------------|-------------------|------------------|
| 大規模データ | 効率的なメモリ使用 | ゼロコピー、ストリーミング |
| GPU アクセラレーション | CUDA/Metal 対応 | candle, tch-rs |
| モデルの可搬性 | 標準フォーマット | ONNX |
| バッチ処理 | レイテンシよりスループット | バッチ推論 |
| 数値精度 | 浮動小数点の扱い | ndarray、f32/f64 を慎重に選ぶ |
| 再現性 | 決定的であること | シード付き乱数、バージョン管理 |

---

## 重要な制約

### メモリ効率

```
RULE: 大きなテンソルをコピーしない
WHY: メモリ帯域がボトルネックになる
RUST: 参照、ビュー、インプレース演算
```

### GPU の活用

```
RULE: スループットを優先する場合はバッチ処理を検討し、待ち時間とメモリ消費を測る。低遅延が必要なら単件処理も比較する
WHY: カーネル起動ごとに GPU のオーバーヘッドがかかる
RUST: バッチサイズ、非同期のデータ読み込み
```

### モデルの可搬性

```
RULE: 標準のモデルフォーマットを使う
WHY: Python で学習し、Rust でデプロイする
RUST: tract または candle 経由の ONNX
```

---

## 下位への追跡 ↓

制約から設計（レイヤー 2）へ:

```
"効率的なデータパイプラインが必要"
    ↓ m10-performance: ストリーミング、バッチ処理
    ↓ polars: 遅延評価

"GPU 推論が必要"
    ↓ m07-concurrency: 非同期のデータ読み込み
    ↓ candle/tch-rs: CUDA バックエンド

"モデルの読み込みが必要"
    ↓ m12-lifecycle: 遅延初期化、キャッシュ
    ↓ tract: ONNX ランタイム
```

---

## ユースケース → フレームワーク

| ユースケース | 推奨 | 理由 |
|----------|-------------|-----|
| 推論のみ | tract (ONNX) | 軽量で可搬性が高い |
| 学習 + 推論 | candle, burn | 純粋な Rust、GPU 対応 |
| PyTorch モデル | tch-rs | 直接バインディング |
| データパイプライン | polars | 高速、遅延評価 |

## 主要な crate

| 目的 | crate |
|---------|-------|
| テンソル | ndarray |
| ONNX 推論 | tract |
| ML フレームワーク | candle, burn |
| PyTorch バインディング | tch-rs |
| データ処理 | polars |
| 埋め込み | fastembed |

## 設計パターン

| パターン | 目的 | 実装 |
|---------|---------|----------------|
| モデルの読み込み | 1 回だけ読み込み、再利用する | `OnceLock<Model>` |
| バッチ処理 | スループット | 集めてから処理する |
| ストリーミング | 大規模データ | イテレータベース |
| GPU の非同期化 | 並列性 | データ読み込みを計算と並列に行う |

## コードパターン: 推論サーバー

```rust
use std::sync::OnceLock;
use tract_onnx::prelude::*;

static MODEL: OnceLock<SimplePlan<TypedFact, Box<dyn TypedOp>, Graph<TypedFact, Box<dyn TypedOp>>>> = OnceLock::new();

fn get_model() -> &'static SimplePlan<...> {
    MODEL.get_or_init(|| {
        tract_onnx::onnx()
            .model_for_path("model.onnx")
            .unwrap()
            .into_optimized()
            .unwrap()
            .into_runnable()
            .unwrap()
    })
}

async fn predict(input: Vec<f32>) -> anyhow::Result<Vec<f32>> {
    let model = get_model();
    let input = tract_ndarray::arr1(&input).into_shape((1, input.len()))?;
    let result = model.run(tvec!(input.into()))?;
    Ok(result[0].to_array_view::<f32>()?.iter().copied().collect())
}
```

## コードパターン: バッチ推論

```rust
async fn batch_predict(inputs: Vec<Vec<f32>>, batch_size: usize) -> Vec<Vec<f32>> {
    let mut results = Vec::with_capacity(inputs.len());

    for batch in inputs.chunks(batch_size) {
        // 入力をバッチテンソルにまとめる
        let batch_tensor = stack_inputs(batch);

        // バッチに対して推論を実行する
        let batch_output = model.run(batch_tensor).await;

        // 結果を分解する
        results.extend(unstack_outputs(batch_output));
    }

    results
}
```

---

## よくある間違い

| 間違い | ドメイン違反 | 修正 |
|---------|-----------------|-----|
| テンソルをクローンする | メモリの無駄 | ビューを使う |
| 単件推論で処理量が不足する | GPU 利用率が低い場合 | バッチ処理 |
| リクエストごとにモデルを読み込む | 遅い | シングルトンパターン |
| 同期的なデータ読み込み | GPU が遊ぶ | 非同期パイプライン |

---

## レイヤー 1 への追跡

| 制約 | レイヤー 2 のパターン | レイヤー 1 の実装 |
|------------|-----------------|------------------------|
| メモリ効率 | ゼロコピー | ndarray のビュー |
| モデルのシングルトン | 遅延初期化 | OnceLock<Model> |
| バッチ処理 | チャンク単位の反復 | chunks() + 並列 |
| GPU の非同期化 | 並行読み込み | tokio::spawn + GPU |

---

## 関連スキル

| 状況 | 参照先 |
|------|-----|
| パフォーマンス | m10-performance |
| 遅延初期化 | m12-lifecycle |
| 非同期パターン | m07-concurrency |
| メモリ効率 | [m01-ownership](../rust-review/references/basics/m01-ownership/guide.md) |

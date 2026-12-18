---
name: domain-iot
description: "IoT アプリを作るときに使う。キーワード: IoT, Internet of Things, sensor, MQTT, device, edge computing, telemetry, actuator, smart home, gateway, protocol, モノのインターネット, センサー, エッジコンピューティング, スマートホーム"
user-invocable: false
---

# IoT ドメイン

> **レイヤー 3: ドメイン制約**

## ドメイン制約 → 設計への含意

| ドメインの規則 | 設計上の制約 | Rust での含意 |
|-------------|-------------------|------------------|
| 信頼できないネットワーク | オフラインファースト | ローカルバッファリング |
| 電力の制約 | 効率的なコード | スリープモード、最小限の割り当て |
| リソースの制限 | 小さなフットプリント | 必要なら no_std |
| セキュリティ | 暗号化された通信 | TLS、署名付きファームウェア |
| 信頼性 | 自己復旧 | ウォッチドッグ、エラー処理 |
| OTA 更新 | 安全なアップグレード | ロールバック機能 |

---

## 重要な制約

### ネットワークの信頼性のなさ

```
RULE: ネットワークはいつでも失敗しうる
WHY: 無線、遠隔地
RUST: ローカルキュー、バックオフ付きのリトライ
```

### 電力管理

```
RULE: 消費電力を最小化する
WHY: バッテリー寿命、エネルギーコスト
RUST: スリープモード、効率的なアルゴリズム
```

### デバイスのセキュリティ

```
RULE: すべての通信を暗号化する
WHY: 物理的にアクセスされうる
RUST: TLS、署名付きメッセージ
```

---

## 下位への追跡 ↓

制約から設計（レイヤー 2）へ:

```
"オフラインファーストの設計が必要"
    ↓ m12-lifecycle: 永続化付きのローカルバッファ
    ↓ m13-domain-error: バックオフ付きのリトライ

"電力効率が必要"
    ↓ domain-embedded: no_std のパターン
    ↓ m10-performance: 割り当てを最小限にする

"信頼できるメッセージングが必要"
    ↓ m07-concurrency: タイムアウト付きの非同期
    ↓ MQTT: QoS レベル
```

---

## 環境の比較

| 環境 | スタック | crate |
|-------------|-------|--------|
| Linux ゲートウェイ | tokio + std | rumqttc, reqwest |
| MCU デバイス | embassy + no_std | embedded-hal |
| ハイブリッド | 処理を分担 | 両方 |

## 主要な crate

| 目的 | crate |
|---------|-------|
| MQTT（std） | rumqttc, paho-mqtt |
| 組み込み | embedded-hal, embassy |
| 非同期（std） | tokio |
| 非同期（no_std） | embassy |
| ロギング（no_std） | defmt |
| ロギング（std） | tracing |

## 設計パターン

| パターン | 目的 | 実装 |
|---------|---------|----------------|
| Pub/Sub | デバイス間通信 | MQTT トピック |
| エッジコンピュート | ローカル処理 | アップロード前にフィルタする |
| OTA 更新 | ファームウェアのアップグレード | 署名 + ロールバック |
| 電力管理 | バッテリー寿命 | スリープ + ウェイクイベント |
| ストア&フォワード | ネットワークの信頼性 | ローカルキュー |

## コードパターン: MQTT クライアント

```rust
use rumqttc::{AsyncClient, MqttOptions, QoS};

async fn run_mqtt() -> anyhow::Result<()> {
    let mut options = MqttOptions::new("device-1", "broker.example.com", 1883);
    options.set_keep_alive(Duration::from_secs(30));

    let (client, mut eventloop) = AsyncClient::new(options, 10);

    // コマンドを購読する
    client.subscribe("devices/device-1/commands", QoS::AtLeastOnce).await?;

    // テレメトリを発行する
    tokio::spawn(async move {
        loop {
            let data = read_sensor().await;
            client.publish("devices/device-1/telemetry", QoS::AtLeastOnce, false, data).await.ok();
            tokio::time::sleep(Duration::from_secs(60)).await;
        }
    });

    // イベントを処理する
    loop {
        match eventloop.poll().await {
            Ok(event) => handle_event(event).await,
            Err(e) => {
                tracing::error!("MQTT error: {}", e);
                tokio::time::sleep(Duration::from_secs(5)).await;
            }
        }
    }
}
```

---

## よくある間違い

| 間違い | ドメイン違反 | 修正 |
|---------|-----------------|-----|
| リトライ処理がない | データの損失 | 指数バックオフ |
| 無線を常時オンにする | バッテリーの消耗 | 送信の合間にスリープする |
| 暗号化なしの MQTT | セキュリティリスク | TLS |
| ローカルバッファがない | ネットワーク障害 = データ損失 | ローカルに永続化する |

---

## レイヤー 1 への追跡

| 制約 | レイヤー 2 のパターン | レイヤー 1 の実装 |
|------------|-----------------|------------------------|
| オフラインファースト | ストア&フォワード | ローカルキュー + フラッシュ |
| 電力効率 | スリープのパターン | タイマーによるウェイク |
| ネットワークの信頼性 | リトライ | tokio-retry, backoff |
| セキュリティ | TLS | rustls, native-tls |

---

## 関連スキル

| 状況 | 参照先 |
|------|-----|
| 組み込みのパターン | domain-embedded |
| 非同期パターン | m07-concurrency |
| エラーからの復旧 | m13-domain-error |
| パフォーマンス | m10-performance |

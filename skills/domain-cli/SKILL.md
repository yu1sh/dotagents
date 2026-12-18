---
name: domain-cli
description: "CLI ツールを作るときに使う。キーワード: CLI, command line, terminal, clap, structopt, argument parsing, subcommand, interactive, TUI, ratatui, crossterm, indicatif, progress bar, colored output, shell completion, config file, environment variable, コマンドライン, ターミナルアプリ, 引数解析"
globs: ["**/Cargo.toml"]
user-invocable: false
---

# CLI ドメイン

> **レイヤー 3: ドメイン制約**

## ドメイン制約 → 設計への含意

| ドメインの規則 | 設計上の制約 | Rust での含意 |
|-------------|-------------------|------------------|
| ユーザーの使いやすさ | 明確なヘルプとエラー | clap の derive マクロ |
| 設定の優先順位 | CLI > env > file | 設定の階層的な読み込み |
| 終了コード | エラー時は非 0 | Result を適切に扱う |
| stdout/stderr | データとエラーを分ける | エラーには eprintln! |
| 中断可能 | Ctrl+C を処理する | シグナル処理 |

---

## 重要な制約

### ユーザーへの伝達

```
RULE: エラーは stderr、データは stdout
WHY: パイプで渡せる出力、スクリプトでの扱いやすさ
RUST: エラーには eprintln!、データには println!
```

### 設定の優先順位

```
RULE: CLI 引数 > 環境変数 > 設定ファイル > デフォルト値
WHY: ユーザーの期待、上書きできること
RUST: clap + figment/config による階層的な設定
```

### 終了コード

```
RULE: エラーがあれば非 0 を返す
WHY: スクリプトとの連携、自動化
RUST: main() -> Result<(), Error> または明示的な exit()
```

---

## 下位への追跡 ↓

制約から設計（レイヤー 2）へ:

```
"引数解析が必要"
    ↓ m05-type-driven: 引数用の構造体を derive する
    ↓ clap: #[derive(Parser)]

"設定の階層化が必要"
    ↓ m09-domain: 設定をドメインオブジェクトにする
    ↓ figment/config: ソースを重ねる

"進捗表示が必要"
    ↓ m12-lifecycle: 進捗バーを RAII にする
    ↓ indicatif: ProgressBar
```

---

## 主要な crate

| 目的 | crate |
|---------|-------|
| 引数解析 | clap |
| 対話式プロンプト | dialoguer |
| プログレスバー | indicatif |
| 色付き出力 | colored |
| ターミナル UI | ratatui |
| ターミナル制御 | crossterm |
| コンソールユーティリティ | console |

## 設計パターン

| パターン | 目的 | 実装 |
|---------|---------|----------------|
| 引数の構造体 | 型安全な引数 | `#[derive(Parser)]` |
| サブコマンド | コマンドの階層 | `#[derive(Subcommand)]` |
| 設定の階層 | 上書きの優先順位 | CLI > env > file |
| 進捗 | ユーザーへのフィードバック | `ProgressBar::new(len)` |

## コードパターン: CLI の構造

```rust
use clap::{Parser, Subcommand};

#[derive(Parser)]
#[command(name = "myapp", about = "My CLI tool")]
struct Cli {
    /// 詳細な出力を有効にする
    #[arg(short, long)]
    verbose: bool,

    #[command(subcommand)]
    command: Commands,
}

#[derive(Subcommand)]
enum Commands {
    /// 新しいプロジェクトを初期化する
    Init { name: String },
    /// アプリケーションを実行する
    Run {
        #[arg(short, long)]
        port: Option<u16>,
    },
}

fn main() -> anyhow::Result<()> {
    let cli = Cli::parse();
    match cli.command {
        Commands::Init { name } => init_project(&name)?,
        Commands::Run { port } => run_server(port.unwrap_or(8080))?,
    }
    Ok(())
}
```

---

## よくある間違い

| 間違い | ドメイン違反 | 修正 |
|---------|-----------------|-----|
| エラーを stdout に出す | パイプが壊れる | eprintln! |
| ヘルプテキストがない | UX が悪い | #[arg(help = "...")] |
| エラーでパニックする | 終了コードが不正 | Result と適切な処理 |
| 長い処理に進捗がない | ユーザーが不安になる | indicatif |

---

## レイヤー 1 への追跡

| 制約 | レイヤー 2 のパターン | レイヤー 1 の実装 |
|------------|-----------------|------------------------|
| 型安全な引数 | derive マクロ | clap Parser |
| エラー処理 | Result の伝播 | anyhow + 終了コード |
| ユーザーへのフィードバック | 進捗の RAII | indicatif ProgressBar |
| 設定の優先順位 | ビルダーパターン | 階層的なソース |

---

## 関連スキル

| 状況 | 参照先 |
|------|-----|
| エラー処理 | m06-error-handling |
| 型駆動の引数 | m05-type-driven |
| 進捗のライフサイクル | m12-lifecycle |
| 非同期 CLI | m07-concurrency |

---
name: cargo-anneal
description: >-
  cargo-anneal の setup または verify の実行、リクエストや初期証明（starter proof）の準備、
  検証の終了コードの診断、Receipt v3 ファイルの解釈に使う（Use when running cargo-anneal
  setup or verify, preparing a request or starter proof, diagnosing verification exits, or
  interpreting a Receipt v3 file）。仕様の詳細な作成や監査（spec-authoring を使う）、
  OOM や Tabu の壁を越える Lean 証明のスケーリング（proof-scaling を使う）、Anneal 自体の編集には使わない。
---

# Anneal で Rust コードを検証する

Anneal が検証できるのは Rust のサブセットである。対応範囲は、インストールされているバージョン、ターゲットトリプル、コンパイルフラグ、スコープによって変わる。`cargo anneal --version` を確認し、意図したリクエストを実行して、そのビルドが何を受け付けるかを確かめる。

Linux では、`ExecSeal` が対象の Lean のプリフライト、エラボレーション、監査をデフォルトでサンドボックス化する（`linux_bwrap` または `linux_landlock_seccomp`。`elaboration_sandbox` に記録される）。一方、Rust のコンパイル（`rustc`）は呼び出し元の権限で動く。信頼できない Rust の入力やビルドスクリプトを扱う場合、Linux 以外のホストの場合、`--allow-unsandboxed-elaboration` を渡す場合は、検証器を隔離された環境で実行する。

## 付属スキル

`cargo-anneal` には 3 つの付属スキルが同梱されている。`cargo anneal skill list` で同梱されているトピックをすべて一覧できる。

- 仕様（`Spec.lean` / `Spec.*`、空虚性（vacuity）、anti-echo、Intent Decisions）の作成、翻訳、監査には **`spec-authoring`**（`cargo anneal skill spec-authoring`）を使う。
- 有界な `execProg` を超えた証明のスケーリング、Lean の RSS やタイムアウトの削減、検証の壁の回避には **`proof-scaling`**（`cargo anneal skill proof-scaling`）を使う。
- 出荷前の境界監査には **`boundary-audit`**（`cargo anneal skill boundary-audit`）を使う。

## プロジェクトの検証を実行する

検証対象の Rust 関数または crate のスコープ、意図するプロパティ、呼び出し側の事前条件を特定する。セットアップが必要な場合は、`cargo anneal setup`（そのバージョンのキャッシュ済みツールチェーンがあれば再利用する）を実行するか、`cargo anneal setup --local-archive <path>` でローカルのアーカイブをインストールする。非対話シェルでは、クリーンアップのプロンプトで止まらないよう、`--clear-old` を渡す（または標準入力を `/dev/null` にリダイレクトする）。`setup` と `verify` では同じユーザーと `XDG_CACHE_HOME` を使う。`--no-default-features` でコンパイルしたビルドには `setup` が無く、`--capture`、`--sysroot`、`--lean` が必須になる。

複数の crate や複数回の実行（たとえばハーメティックなビルドシステムや CI）でコンパイル済みの `.olean` を再利用するには、`--olean-cache-dir <DIR>` または `ANNEAL_OLEAN_CACHE_DIR=<DIR>` で、`verify` を 1 つの共有キャッシュに向ける。フラグは環境変数より優先され、空の環境変数は未設定として扱われ、どちらも `XDG_CACHE_HOME`（または `HOME`）配下のユーザーごとのデフォルトを置き換える。エントリは内容でキー付けされ（`<DIR>/v2/<merkle_key>/`）、アトミックに公開されるので、並行する実行どうしでディレクトリを共有できる。キャッシュヒットは、そのエントリ自身が記録したダイジェストを根拠に信頼される。これは破損を検出できるが、悪意のある書き込み者は検出できない。したがって `<DIR>` に書き込めるものはすべて、それを読む実行と同じだけ信頼できなければならない。チェックアウトの外に置くこと（`verify` は、作業ディレクトリまたは入力ディレクトリ（マニフェスト、証明、リクエスト、`rustc` のソースディレクトリ）の内側にあるか、それらを含むルートを拒否する。ただし、`HOME` のようにそれを厳密に含むディレクトリから実行した場合、デフォルトと同様に、ユーザーごとのキャッシュベース（`XDG_CACHE_HOME`、`~/.cache`、`~/Library/Caches`）配下のルートは受け付ける）。また、信頼できない Rust 入力に対する実行や `--allow-unsandboxed-elaboration` を付けた実行は、信頼されたキャッシュから書き込みを分離すること（`cargo-anneal` 自体は `--allow-unsandboxed-elaboration` のもとでディスクキャッシュの読み書きを無効にする。`--no-rebuild-bundled` も渡す場合は `--prebuilt-dir` と組み合わせる。封じ込められていないエラボレーターは、依然として呼び出し元の UID を共有する）。`--olean-cache-dir` は `--no-cache` と併用できず、`--receipt-out` は使用中のキャッシュディレクトリの内側を指してはならない。

インストール済みのオムニバスツールチェーンの外にあるビルド済み `.olean` バンドルを使う場合（たとえば Nix のレイアウトや、Lean ツリーとは別にビルドした `cargo-anneal` を使う場合）は、バンドルの `manifest.json` があるディレクトリを `--prebuilt-dir <DIR>` で指定する。これはインストール済みオムニバスバンドルの `share/anneal/prebuilt` を置き換え（`--lean` はそのプレフィックスより上をたどらない）、明示的な `--lean` や `--no-default-features` のビルドとも併用できる。環境変数は無い。共有キャッシュと同様に、バンドルは保存された状態のまま信頼される。`verify` は次のものを拒否する。作業ディレクトリまたは入力ディレクトリの内側にあるか、それらを含むディレクトリ、広すぎるルートや一時的なルート（`/tmp`、`/var/tmp`）、全員書き込み可能、または他者/プライマリグループ以外が書き込み可能なパーミッション、存在しないディレクトリまたはマニフェスト、シンボリックリンクのディレクトリまたは祖先、別のキャッシュ形式のマニフェスト。また、バンドルが異なる入力で列挙しているモジュールは、再コンパイルせずに失敗する。バンドルに列挙されていないモジュールは、引き続きディスクキャッシュを使うかコンパイルする。`--prebuilt-dir` は `--no-cache` と併用できず、`--receipt-out` はその内側を指してはならない。

検証を実行し（デフォルトは標準出力への `--format human`）、`--receipt-out` で Receipt Schema v3 の JSON ファイルをアトミックに書き出す（または `--format json` を渡して JSON を標準出力にストリームする）。プロセスの終了コード（`0` は検証成功、`1` は検証失敗、`2` は運用/引数エラー、`3` は `--fast-check` でエラボレーションは通ったがカーネルのリプレイは行っていない）を、Receipt ファイルと並ぶ正式な結果として扱う（`--receipt-out` は、入力の検証が済んだ後で、既存の入力でない通常ファイルを消去する。これにより、中断または失敗した実行が古い成功を残さない。一方、引数やエイリアスの早期拒否は、出力先に触れずに `2` で終了する）。

```sh
cargo anneal verify --request path/to/request.json --receipt-out path/to/receipt.json
```

出力と診断のフラグ:
- `--format human|json|auto`: デフォルトは `human` で、5 段階の判定カードを表示する（`[OK]` は汚染がなく警告のない crate 全体の実行のみ、`[SCOPED]` は `selected_unit`、`[WARN]` は `spec_warnings` がある場合、`[TAINTED]` は `--allow-*` を使った場合、`[FAIL]` は失敗時）。Receipt v3 の JSON を標準出力でパイプするには `--format json` を渡す。人間向け出力と並べて JSON をアトミックに保存するには `--receipt-out <path>` を渡す。
- `--color auto|always|never`、`-q`/`--quiet`、`-v`/`--verbose`: ANSI のスタイル（`auto` はストリームの `isatty`、`CARGO_TERM_COLOR`、`NO_COLOR`、`TERM=dumb` に従う）、簡潔な要約（taint や警告の注意書きは決して隠さない）、省略なしの診断/行ごとの進捗を制御する。
- `--timing-sidecar-out <path>`: フェーズごとのタイミング、キャッシュヒット、サブプロセス数の JSON を、Receipt Schema v3 の厳密に外側へアトミックに書き出す（検証入力がエイリアス検査を通過した時点で消去される。完了した検証と、プリフライト後の検証失敗の際に書き出される。ただしアーティファクトの保持や出力書き込みが失敗または抑止された場合を除く。`--fast-check` および `--batch` とは併用できない）。

その他のエントリポイント:
- Cargo パッケージ: `cargo anneal verify --manifest-path path/to/Cargo.toml --proof-dir path/to/proofs [--exclude-trait <trait> ...] [--no-default-features] [--features <list>] [--all-features]`
- 入力を明示するビルドシステム: `cargo anneal verify rustc <crate_root> --crate-name <name> [--exclude-trait <trait> ...] [--env KEY=VALUE ...] --spec-file <Mod>=<path> --proof-file <Mod>=<path> ...`
- 複数ユニットのバッチ実行: `cargo anneal verify --batch path/to/manifest.json`（任意で `--batch-jobs <k>`）は、複数のリクエストユニットを 1 つのプロセスで検証する（読み取り専用のツールチェーンキャッシュを償却しつつ、ユニットごとのステージング、`Checker`、Receipt v3 の分離は保つ）。マニフェスト（`{"schema_version": 1, "units": [...]}`）には、各ユニットの `id`、`request`、および任意の `receipt_out`、`timing_sidecar_out`、`artifacts` を列挙する。ユニット内の相対パスは、正規化したマニフェストディレクトリを基準に解決される。ステージング前の検証は、次の場合に fail closed（失敗側に倒す。終了コード `2`、既存ファイルには触れない）となる。ユニットの出力が不正、`--overwrite-artifacts` または `--export-lean-lib` のもとで `artifacts` が UTF-8 でないか省略されている、ID が重複している、制御文字がある、ユニット間で出力・入力・アーティファクト・マニフェストのいずれかがエイリアスしている、`--olean-cache-dir` / `--prebuilt-dir` がマニフェストまたはいずれかのユニットの入力と重なっている。各ユニットは、そのユニットのすべての検証入力がエイリアス検査を通過した時点で、自身の既存の `receipt_out` と `timing_sidecar_out` を消去する。バッチの終了コードは、ユニットごとの結果を集約する（すべて成功なら `0`、運用/ツールエラーが 1 つでもあれば `2`、そうでなく検証失敗が 1 つでもあれば `1`）。

## リクエストと初期証明を作成する

Cargo パッケージ内で `cargo anneal init` を実行し、`proof/Spec.lean` と `proof/Proof.lean` の雛形を作る（注意: パッケージモードの `init` は、`Proof.lean` に意図的に `exact ?_` のプレースホルダーを出力する。`verify` が `0` で終了するには、これらを証明しなければならない。完全ですぐに通る 4 ファイルの `zero()` 例が必要なら `cargo anneal init --standalone` を使う。完全で実行可能な `v1` または `v2` の例を出力するには `cargo anneal skill --example [--profile v2]` を使う）。capture が MIR Profile v2 を出力する場合は、`init` に `--profile v2`（デフォルトは `v1`。`--standalone` とは併用不可）を渡すと、`SpecsV2` の初期ファイルが得られる。スタンドアロンのファイルは一時ディレクトリに保存して環境のテストに使う。これは、キャプチャされた MIR モデルで、引数なしの safe な関数の停止性と、ゼロの返り値を証明する。

1. リクエストスキーマ `1` では、`scope` を `{"kind": "selected_unit", "roots": ["mod::fn"]}`（`UnitTheorem`）または `{"kind": "crate"}`（`CrateTheorem`）に設定する。crate スコープでは、任意の `"excluded_traits"` リスト（または繰り返し指定できる `--exclude-trait`）も受け付ける。値は閉じた許可リスト `core::fmt::Debug`、`core::fmt::Display`、`core::error::Error` から選ぶ。capture は、それらのトレイトのローカル impl を、検証対象のどの本体からも到達できないことを証明した後に限って除外する（`unsafe` コードやインラインアセンブリを含む項目は引き続き必須）。Receipt v3 は、除外された census 項目を `excluded_items` に開示し、未検証/到達不能であることの明示的な注記を `assumptions` に追記する。capture が MIR Profile v2 を出力する場合（`capture.json`、`program.mir_profile_version = 2`。たとえば参照、生ポインタ、スライスの場合）、ルートは `Trusted.CrateV2` 上の `UnitTheoremV2` / `CrateTheoremV2` になるため、`specification` は `Trusted.MirSemantics.SpecsV2` を指名しなければならない。`edition`、`target`、`cfg`、任意の `env`（`env!`/`option_env!` 用の `KEY -> VALUE` マップ）、`source_files`（`crate_root` を含む）は、`source_root` 配下のクリーンな相対パスで指定する。`library/core` 自体を検証する場合に限り、`"stdlib_crate": "core"`（`verify rustc --stdlib-crate core`）を、`--allow-stdlib-crate`（Receipt を taint する）、`crate_name` を `core`、選択したルート、`core` が読むステージング済みの `library/` ファイルすべてとともに設定する。これにより `core` 自身の言語項目が許可され、Receipt の `configuration` にそれが記録される。
2. 契約は `specification` モジュール（デフォルトは `Spec.specs`、`Specs.safety`、`Specs.property`）に、証明は `proof` モジュール（`Proof.verify`）に書く。`unsafe` 関数では、実際の呼び出し側の事前条件を `Specs.safety` に表現する。`False` は、呼び出し側がゼロであることを空虚に認めてしまう。証明のデバッグ中は `scope`、`cfg`、仕様を固定し、仕様を変更する前には必ず **`spec-authoring`** に従う。
3. Lean のターゲットは `module` モードで書く（`cargo anneal skill --example` に合わせる。従来の非 `module` ファイルなら `module` を省略する）。`Spec` は `module`、`prelude`、`public import Trusted.MirSemantics`、`@[expose] public section ... end` で始め、`Proof` は `module`、`prelude`、`public import Expected`、非公開の `import Anneal.*`、`public theorem Proof.verify : Expected.claim` で始める。`cargo anneal` に同梱された、3 公理の `Anneal.*` ライブラリ（`Anneal.MirWp`、`Anneal.LoopInv`、`Anneal.BitVec`、`Anneal.LinearArith`、`Anneal.BitTrieLrat`。カテゴリ別ガイドは `cargo anneal skill proof-scaling`、正式な一覧はインストール済みの `share/anneal/theory/` ディレクトリ内の `bundle-manifest.json`）は、証明モジュールだけがインポートできる（`specification` モジュールは不可）。インポートされたときにオンデマンドでコンパイルされ、監査される。
4. Lean のインポートは絞る。`prelude` と、対象を絞った `Init.*` モジュールだけをインポートする（`~4` インポート、ピーク RSS は `~152 MiB`）。モノリシックな `import Init`（`~473 MiB`）は、ピン留めされた `verify` では `--allow-unpinned-lean` を渡さない限り fail closed（失敗側に倒す）となる。`--lean-memory-mb <MB>` を渡す（または `systemd-run --user --scope -p MemoryMax=...` のようなホストの cgroup メモリ上限の中で実行する）。crate 全体のインスペクターの `result.json` がデフォルトの `128 MiB` の上限を超える場合は、`--max-inspector-output-bytes <BYTES>`（最大 `1 GiB`）を渡す。Lean の子プロセスが実時間の制限（デフォルトは `600` 秒）を超える場合は、`--child-timeout-secs <SECS>`（最大 `86400`）で引き上げる。

例を応用する場合は、`--artifacts <new-dir>` を渡す。`capture/capture.json` の `selected` と `program`、および `generated/Expected.lean` のゴールを確認する。アーティファクトの保持は、既存のパスには決して書き込まない。同じパスに再実行するには `--overwrite-artifacts` を追加する。これは、空のディレクトリ、または `verify` が書く `.cargo-anneal-artifacts` マーカーを持つディレクトリだけを置き換え（シンボリックリンク、作業ディレクトリや検証入力を含むディレクトリ、想定外のエントリを含むものは決して置き換えない）、先に以前の `result.json` と `lean-lib/` を削除する。
`execProg` や `simp` を直接使う方法が行き詰まったら、すぐに **`proof-scaling`** に移る。

## Tarjan SCC によるシャーディングで crate の証明をスケールさせる

キャプチャされた MIR が `--shard-min-bodies`（デフォルト `20`）を超えると、`cargo anneal` は `Captured` を、強連結成分に沿って、callee を先にしたトポロジカル順（`Captured.Shard_000 .. Captured.Shard_<K-1>`）で自動的にシャーディングし、`generated/Proof/IdTree.lean`（`Proof.IdTree.idDecisionTree`）と `capture/capture_shards.json` を出力する。シャーディングは、`Proof/Shard_<k>.lean` を書いてシャードごとの `.olean` を増分キャッシュしない限り、`Proof` からは透過的である。

- しきい値は `--shard-min-bodies <N>`（デフォルト `20`）、`--shard-max-bodies <N>`（デフォルト `20`、`>= 1`）、`--shard-max-ast-nodes <NODES>`（デフォルト `2500`、`>= 1`）で調整する。
- 予約済みのトップレベル名前空間（`Captured.*`、`Expected.*`、`Trusted.*`、`Anneal.*`、`Init`、`Std`、`Lean`、`Lake`、`TrustedBoundary`）は、作成したファイルで隠蔽（シャドウ）できない（生成される `Captured.Shard_*` も含む）。シャーディングが有効なとき、`cargo anneal` は `generated/Proof/IdTree.lean`（`Proof.IdTree`）を生成し、作成者はシャードごとの証明を整理してキャッシュするために `Proof/Shard_<k>.lean` モジュールを用意できる。`Captured.body_N` や位置インデックスを参照する、本体が `>20` 個の既存の証明は、`Body.identity` キーまたはシャードごとのインポートに切り替えなければならない（または `--shard-min-bodies` を渡してしきい値を調整する）。
- 静的 DAG のトポロジープラン（`anneal-shards.json`）は、`cargo anneal shard-plan`（`--request` または `--manifest-path`、および `--write` または `--check`）で生成または検証できる。チェックイン済みのプランで `cargo anneal verify` を関門にするには `--verify-shard-plan <PATH>` を使う。

```sh
cargo anneal shard-plan --manifest-path Cargo.toml --write anneal-shards.json
cargo anneal verify --manifest-path Cargo.toml --proof-dir proof --verify-shard-plan anneal-shards.json
```

シャードの `identities`、`callee_shards`、`has_cycle`、`oversized_scc`、シャードのパッキング上限を保つ編集では `anneal-shards.json` は変わらない。一方、SCC の構造やシャード間のエッジの変更、AST/本体のシャードの再パッキングは、再生成の手順を示して fail closed（失敗側に倒す）となる。シャーディングされた capture は、`program.bodies` を、callee を先にした正準な Tarjan SCC 順に並べ替え、`entryDefId := 0` が正準の本体 `0` を選ぶ。そのため、シャーディングされた crate の仕様では、対象の本体を `entryDefId` や位置の本体インデックスではなく `Body.identity` で特定すべきである。シャーディングが有効なとき、Receipt v3 には `capture_shards_sha256` と `shards`（`total_sccs`、`cyclic_sccs`、`total_shards`、`id_tree_sha256`、シャードごとのメタデータ）が追加される。

## 失敗を診断し、Receipt v3 を正直に読む

`status`、`phase`、`detail`、および実行可能な `hint` があればそれらをあわせて確認する。標準出力が空なら標準エラー出力を確認する。

- `unsupported`: リクエスト/セレクタ/パスの不正を直す。または、このバージョンが拒否したターゲットや Rust の構文を正確に報告する。
- `compiler_failed`: 報告された Rust の診断を先に直す。
- `tool_failed`: 名指しされたセットアップ、capture、サンドボックス、アーティファクトのフェーズを診断する。
- `proof_failed`: **ステップ 0 — 証明をいじる前に、Day-2 の Rust バグを切り分ける。** まず、Receipt に構造化された `"reason"`（`"heartbeat_limit_exceeded"` または `"recursion_depth_exceeded"`）があるかを確認する。`"reason"` を伴う `proof_failed` は、作成した `Proof` モジュール内での決定的な Lean のリソース制限であり、証明や仕様の却下ではない。ミュータントを倒した（mutant kill）ものとして扱ってはならない。そうでなければ、`generated/Expected.lean` と `capture/Captured.lean`（シャーディングされている場合は `capture/Captured/Shard_*.lean`）を Rust の実装と比較し、Rust コードが実際に仕様に違反していないか（境界/オーバーフローのガードの欠如、off-by-one、意図しないパニック経路）を確認する。証明を通すために `Specs.safety` や `Specs.property` を黙って弱めてはならない。実装と意図の不一致は、すべてユーザーにエスカレーションする。

診断のためには、`--artifacts <dir>` を付けて再実行する（`--export-lean-lib` を加えると、Door-1 で検証された `.olean` ファイルを `<dir>/lean-lib/` にコピーする。`proof_failed` の終了コード `1` では `proof` の `.olean` を省き、`tool_failed` の終了コード `2` では何もエクスポートしない）。Receipt Schema v3（`"schema_version": 3`）は、次の各フラグにわたって、フラグ駆動の一様な Taint 法則（Uniform Flag-Driven Taint Law）を強制する。`--allow-unpinned-lean`（`unpinned_lean` を記録）、`--allow-unsandboxed-elaboration`（`"elaboration_sandbox": "none"`）、`--allow-sorry-in-proof`（`proof` モジュールのみ `sorry_declarations` を記録）、`--allow-unstable-feature <NAME>`（`unstable_features` を記録）、`--allow-stdlib-crate`。各フラグは標準エラー出力に `TAINTED` を表示し、`taint_reasons` に `unpinned_lean`、`unsandboxed_elaboration`、`sorry_in_proof`、`unmodeled_unstable_features`、`unauthenticated_stdlib_crate` を追記する。
証明を素早く反復する内側のループには `--fast-check` を使う。これは capture、ツールチェーンの許可、仕様のプリフライト、Lean のエラボレーションを実行し、`[6/6]` のカーネルリプレイとターゲット監査をスキップする。taint として `fast_check_dev_mode` と `UNVERIFIED_DEV_ONLY` を出し、`3` で終了し（決して `0` にはならない）、Receipt v3 の JSON は決して生成せず、`--receipt-out`、`--timing-sidecar-out`、`--batch`、`--artifacts`、`--overwrite-artifacts`、`--export-lean-lib`、`--paranoid-quorum`、`--format json` を拒否する。検証したと主張する前に、`--fast-check` なしで再実行する。

終了コード `0`（`selected_unit_verified` / `crate_verified`、または `taint_reasons` が空でない場合は `tainted_*`）では、`status`、`taint_reasons`、`elaboration_sandbox`、`scope`、`configuration`、`audit.specificationClosure`、および仕様の宣言そのものを確認する。報告は正直に行う。検証された正確なユニット、`cfg`/ターゲットトリプル、サンドボックスや taint の但し書き、非空虚性（`Specs.safety`）、重要な仮定、未検証の呼び出し側や保留中の検査を明記する。

## 出荷前の境界監査

終了コード `0` の後に出荷する前に、次の場合は `cargo anneal skill boundary-audit` を実行する。`unsafe`、`extern`、`asm!`、`mir_profile_version = 2`、カスタムの `configuration`、`taint_reasons`、`excluded_items`、`assumed_stubs`、`observed_anneal_unstable_features`、`spec_warnings`、アルファ版のベースラインを超える `deferred`、または Miri の不一致や疑わしい `unsafe` の通過がある場合である。反復作業中や、`mir_profile_version = 1` の safe なデフォルト設定では省略する。監査役は新しいものを使う。バグ報告のドラフトは、確認と承認を得た後にのみ作る。

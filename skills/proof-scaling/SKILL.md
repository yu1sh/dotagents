---
name: proof-scaling
description: >-
  Anneal の Lean モジュールで `Expected.claim` を証明するとき、Lean の RSS や
  heartbeat のタイムアウトを診断するとき、`Model + DomainProof` と `MirRefines`
  のどちらを使うか選ぶとき、TrustedBoundary 下で Pass-1 の `Anneal.*` 補題を
  書くときに使う（Use when proving `Expected.claim`, diagnosing Lean RSS or
  heartbeat timeouts, choosing `Model + DomainProof` vs `MirRefines`, authoring
  Pass-1 `Anneal.*` lemmas under TrustedBoundary）。CLI の基本には使わない
  （cargo-anneal を使う）。仕様の変更にも使わない（spec-authoring を使う）。
---

# Anneal の Lean 証明をスケールさせる

`Spec.lean` / `Spec.*` が確定（`spec-authoring`）した後で、`execProg` の直接的な簡約が行き詰まる、メモリを使い果たす、またはカーネルの簡約限界に達したときに、このスキルを使う。証明を通すために `Specs.safety` や `Specs.property` を弱めてはならない。

## ステップ 1: 環境と MIR サポートの事前確認

証明を分解する前に、ツールチェーンが対象を実際にキャプチャできているか確認する。

1. `cargo anneal verify ... --artifacts <dir>` を一度実行し、`capture/capture.json`（`selected`, `program`）と `generated/Expected.lean` を確認する。`unsupported` や `compiler_failed` が出た場合は、やみくもにリファクタリングせず、サポートされていない Rust 構文を正確に報告して止まる。
2. ホストのメモリ予算を守る。`lake env lean` をコールドで繰り返し実行するより、対話的な Lean 4 LSP クエリを優先する（エディタ、ホストの `lake serve`、または Anneal リポジトリのチェックアウト内なら、`lakefile` なしの `request.json` ユニットと、`.lean` を編集しないメモリ上の `try` タクティクチェックに使える `ci/anneal-lsp`。問題がなくなったら最終 Receipt を `cargo anneal verify` で検証する）。上限のない `lean` ビルドを並列に起動してはならない。Anneal リポジトリのチェックアウト内では、CLI の `lean` / `lake` / `cargo` 呼び出しを `ci/anneal-lean-run` で包む。リポジトリのチェックアウト外では、`cargo anneal` に `--lean-memory-mb <MB>` を渡すか、CLI の `lake` / `lean` ビルドを OS の cgroup メモリ上限で包む。委譲された `systemd --user` の Linux ホストでは、`ci/anneal-lean-run` がユーザーマネージャの `UnitPath` にある `anneal-workloads.slice`（`MemoryMax`、94% の `MemoryHigh`、`MemorySwapMax=0`、40% PSI で `ManagedOOMMemoryPressure=kill`。変更時に `systemd --user` を再読み込みする）を整合させ、スコープの `MemoryMax` / `MemorySwapMax=0` の上限を適用する（`--memory-max-mb <MB>` はその `MemoryMax` と、そこから導出される `lean -M` を上書きする。cgroup で上限が付いたホストでは、`--unsafe-ignore-cgroup` を渡さない限りスライスの上限に丸められる）。アクティブな Linux ユーザー `systemd` スコープがない場合（非 systemd の Linux と macOS を含む）、`ci/anneal-lean-run` は OS のメモリ上限を**一切**適用しない（`--memory-max-mb <MB>` が設定するのは、直接の `lean` と `lake env lean` に対する Lean の `-M` アロケータフラグだけで、`lake build` や `cargo` には効かない）。これとは別に、`cargo anneal verify --lean-memory-mb <MB>` は、`systemd` の有無にかかわらず、`cargo-anneal` 内部の Lean 実行に `-M` を設定する（モードごとの下限に従う）。
3. **Day-2 の Rust バグ**を先に診断する（`cargo-anneal` のステップ 0）。`Expected.lean` から Rust のガード漏れや誤った分岐が分かった場合は、タクティクを調整する前に Rust を直すか、仕様の不一致をエスカレーションする。

## ステップ 2: 適切な証明アーキテクチャを選ぶ

コードのパターンに合う最小の分解を選ぶ。

- **`Model + DomainProof`（純粋・算術・ビット演算のコード）:** 純粋で綺麗な Lean モデル `M` を MIR 実行から分離する。`MirRefinesModel`（キャプチャした MIR が UB や発散なしに `M x` を返すこと）を WP/PureLift で一度証明し、その後 `M` 上で `Spec (M x)` を純粋に数学的に証明する（`DomainProof`）。
- **`Scalar == unsafe SIMD`（最適化・SIMD コード）:** 本番の Rust を遅い「検証可能な」コードに書き換えるのではなく、`unsafe` / ベクトル化された MIR と、単純なスカラ参照モデルとの等価性（または精緻化）を証明する。
- **`Expected.lean` に触れない:** `Expected.claim` を迂回したり、公理やタクティクを `Spec.*` に紛れ込ませたりしてはならない。`PureLift` / `MirWp` が内側のブロックをきれいに解消できない場合は、綺麗な境界のサブ補題で不変条件を精緻化する。

## ステップ 3: 証明書優先と 6 つの代数的表現転換

まず `cargo anneal` に同梱されている `Anneal.*` の証明書・補題ライブラリを使い（インストール済みバンドルでは `share/anneal/theory/bundle-manifest.json` に一覧がある）、そのうえで構造的な表現転換を適用する。

**同梱の証明書・補題モジュール（`cargo anneal` に同梱）:**
<!-- pass1-bundled-modules:begin -->
- 手動 WP ゼロの MIR 抽象解釈 PCC（`AutoProve`、符号なし・符号付き
  `i8`..`i128`/`isize`、`bool`、`unit`、Bourdoncle のカットポイント）:
  `Anneal.AiPcc`, `Anneal.AiPcc.MirPcc`, `Anneal.AiPcc.MirBridge`,
  `Anneal.AiPcc.MirTransfer`, `Anneal.AiPcc.ReducedProduct`,
  `Anneal.AiPcc.Tnum`, `Anneal.AiPcc.WrappedInterval`, `Anneal.AiPcc.BitArith`
- 線形算術の Farkas 証明書（制限付き理論モジュールでの `omega` の代替）:
  `Anneal.LinearArith`
- ビットベクタ/SAT の LRAT 証明書と線形 `BitVec` オフセット正規化
  （制限付き理論モジュールでの `bv_decide` の代替）: `Anneal.BitTrieLrat`,
  `Anneal.BitVec`, `Anneal.BitVecArith`, `Anneal.PureLift.BvLin`
- 古典的な排中律とコアの `Init` ヘルパー（制限付き理論モジュールでの
  `by_cases` の代替）: `Anneal.ClassicalEm`, `Anneal.InitLemmas`,
  `Anneal.NatBitwise`
- MIR WP、ステップコア、記号実行、エンベロープの健全性:
  `Anneal.MirWp`, `Anneal.MirWp.Core`, `Anneal.MirWp.Execution`,
  `Anneal.MirWp.Reflection`, `Anneal.MirWp.Scalars`, `Anneal.MirWp.V2Memory`,
  `Anneal.MirWp.V2ReturnMem`, `Anneal.MirWp.V2StepShield`, `Anneal.Wp`,
  `Anneal.Scalar`,
  `Anneal.MirTotal.Ops`, `Anneal.MirTotal.StepCore`, `Anneal.MirSymExec`,
  `Anneal.MirSymExec.Bits`, `Anneal.MirSymExecCall`, `Anneal.Framework`,
  `Anneal.Framework.Link`, `Anneal.Framework.StepWp`
- ループ不変条件、バイト/チャンクのレイアウト、強制評価、`whnf`/書き換えの
  ファイアウォール、パスツリー、SCC シャーディング: `Anneal.LoopInv`,
  `Anneal.LeBytes`, `Anneal.ListChunks`, `Anneal.SpineForce`,
  `Anneal.Firewall`, `Anneal.PTree`, `Anneal.SccSharding`,
  `Anneal.SccSharding.BinChunkTree`, `Anneal.SccSharding.InterprocCallModel`
<!-- pass1-bundled-modules:end -->

注: `Anneal.MirTotal.Ops`、`Anneal.MirTotal.StepCore`、`Anneal.PureLift.BvLin` は上記のとおり `cargo anneal` に同梱されている。一方、Anneal ソースチェックアウト内の未同梱モジュール（`Anneal.PureLift`、`Anneal.Simd`、`Anneal.Core`、および `MirTotal` と `PureLift` の残り）は、リポジトリツリー内でのみ使える（同梱分は `bundle-manifest.json` に一覧がある）。

**`Anneal.LinearArith`（と `ci/farkas_cert_gen.py`）を使う場面と使い方:**
`omega` が使えない、またはカーネルの簡約が停滞する Pass-1（`prelude` + `Init.*` のみ）の証明で、多変数の線形 `Nat`/`Int` 不等式や、パリティ/アラインメントの floor カットを証明するときに `Anneal.LinearArith`（`cargo-anneal` と `google/anneal` の両方に同梱）を使う（ビット演算や SAT の問題には `Anneal.BitVec`/`Anneal.BitTrieLrat` を、閉じた定数には `rfl` を使う）。`NatCutGoal`/`IntCutGoal` と `List CutStep` の証明を直接書き、`checkNatCutGoal_sound`/`checkIntCutGoal_sound` と `rfl` で検査する。Anneal ソースチェックアウト内（単体の `cargo-anneal` ではインストールされない）では、`python3 ci/farkas_cert_gen.py` に `--domain <nat|int>`、`--hyp "..."`、`--goal "..."` を渡して実行する（またはスクリプトを `https://github.com/google/anneal` から取得する）。Lean のデフォルトの `maxRecDepth=512` と `--max-nodes` の探索予算に収まる、バランスの取れた証明書が出力される。

**カーネル再帰と `whnf` のガードレール（
[`#4292`](https://github.com/google/zerocopy/issues/4292) /
[`#4295`](https://github.com/google/zerocopy/issues/4295) の罠を避ける）:**
- **非巡回のスカラ/符号付き安全性には、まず `Anneal.AiPcc.MirPcc`（`AutoProve`）を使う:** `AutoProve.bodyVerified_of_autoVerifyAcyclic rfl rfl rfl` は、手動の WP ステップなしで、符号なし/符号付き整数、`bool`、`unit` の本体に対する `BodyVerified` を解消する。ループには、`AutoProve.bodyVerified_of_autoVerifyCutpoints` が、呼び出し側が与える Bourdoncle カットポイントの `MirAbsEnv` 不変条件を一括で検証する。
- **符号付きキャストと `BitVec 128` 算術には抽象モジュラス `N` を使う:** カーネルの `whnf` の中で `Int.subNatNat (2^128) k` や具体的な `2^64`/`2^128` の数値リテラルを展開してはならない（Lean の C++ カーネルが `(kernel) deep recursion detected` に陥る）。`Anneal.MirWp.Scalars` 経由で書き換える: `evalIntToIntCast_signed_of_nonneg`, `evalIntToIntCast_signed_of_neg`, `evalIntToIntCast_signed_same_width`, `decodeScalar_signed_of_lt_half`, `decodeScalar_signed_of_ge_half`, `truncateScalar_unsigned_eq`, `truncateScalar_signed_eq`, `evalBinOp_{bitAnd,bitOr,bitXor,shl_unsigned,shr_unsigned}_eq`, `evalBinOp_{add_unsigned,cmp}_eq`。
- **フラットなエントリローカル:** ローカル変数やストレージ注釈が多い本体では、`entryLocalsTail body` を一度だけ具体的な `tail : List LocalSlot` として事前計算し（`hTail : entryLocalsTail body = tail := rfl`）、`initLocalsLoop_eq_entryLocals hValid (by decide) hTail` で `initLocalsLoop body args 0 body.locals` を `entryLocals body args tail` に書き換える。その等式を `Anneal.MirWp.safe_of_entryLocals` / `returns_of_entryLocals` / `executes_of_entryLocals` に渡す。`initLocalsLoop` / `hasStorageAnnotation` を繰り返し展開してはならない。

  ```lean
  -- プレースホルダ（`[...]`、`hSafeFromEntryLocals`）を自分の `body` に合わせて置き換える:
  private def myTail : List LocalSlot := [...] -- 具体的な `entryLocalsTail`
  private theorem myTail_eq : entryLocalsTail body = myTail := rfl
  -- 証明内（`hValid : ValidEntryArgs body args`）:
  have hLoc := initLocalsLoop_eq_entryLocals hValid (by decide) myTail_eq
  exact safe_of_entryLocals hLoc hSafeFromEntryLocals -- プレースホルダの証明
  ```
- **`prelude` の中置演算子と `module` のインポート:** `prelude` の下では、`Nat` 算術と等式の型クラスインスタンスは `Init.Prelude` にあるが、中置の `%`、`/`、`==` の構文にはインポートの閉包に `Init.Notation` が必要である（`Trusted.*` の各モジュールは必ずこれを取り込むが、`Init.Prelude` だけをインポートする単独の `prelude` モジュールは `expected token` で構文解析に失敗する）。`Nat.mod a b`、`Nat.div a b`、`Nat.beq a b` を使う（または `Trusted.*` の外で `Init.Notation` をインポートする）。`module` ファイルでは、公開シグネチャに必要な宣言に `public import` を使う。実行可能な Profile v2 の `SpecsV2` + `UnitTheoremV2` テンプレートは `cargo anneal skill --example --profile v2` で得られる。
- **`zetaHave` とデッドブランチの `Decidable` の罠に注意する:** 大きな具体式を持つ未使用の `have` 束縛を、`rfl` / `decide` / `dsimp` をまたいでスコープに残してはならない。また、記号的な `2^64`/`2^128` の不等式に対する `if h : P then ... else ...` を、先に `ite_prop_true` / `ite_prop_false` または `Anneal.InitLemmas`（`nat_mod_*`, `nat_div_*`, `int_ofNat_*`, `int_subNatNat_*`, `bool_*`）でブランチを解消せずに簡約してはならない。`let` 束縛された `Ops.lean` の本体に `rw` する前に `dsimp only` を実行する。`rw` は各 `let` を非依存の `have` に変え、`dsimp only`（`zetaHave := false`）はそれに手を付けないからである。
- **`Ops.lean` を展開するより、スカラの閉じた形を優先する（`Anneal.MirWp.Scalars`）:**
  - デコード: `decodeScalar_unsigned_of_lt`, `decodeScalar_signed_of_lt_half`, `decodeScalar_signed_of_ge_half`, `truncateScalar_unsigned_eq`, `truncateScalar_signed_eq`。
  - キャスト: `evalIntToIntCast_unsigned`, `evalIntToIntCast_signed_of_nonneg`, `evalIntToIntCast_signed_of_neg`, `evalIntToIntCast_signed_same_width`, `evalIntToIntCast_bool`。
  - すべての幅と符号に対する算術とシフト（`decodeScalar` を用いた形）: `evalBinOp_add_eq`, `evalBinOp_sub_eq`, `evalBinOp_mul_eq`, `evalBinOp_shl_eq`, `evalBinOp_shr_eq`。
  - 符号なしの閉じた形: `evalBinOp_add_unsigned_eq`, `evalBinOp_sub_unsigned_eq`, `evalBinOp_mul_unsigned_eq`, `evalBinOp_shl_unsigned_eq`, `evalBinOp_shr_unsigned_eq`, `evalBinOp_shl_unsigned_signed_rhs_eq`, `evalBinOp_shr_unsigned_signed_rhs_eq`（型なしの `i32` やその他の符号付きシフト量リテラル用）、およびオーバーフローなしの場合の `evalBinOp_addUnchecked_unsigned_of_lt`, `evalBinOp_mulUnchecked_unsigned_of_lt`, `evalBinOp_subUnchecked_unsigned_of_le`。
  - ビット演算と比較: `evalBinOp_bitAnd_eq`, `evalBinOp_bitOr_eq`, `evalBinOp_bitXor_eq`, `evalBinOp_cmp_eq`。
  - 負の値は抽象モジュラスの背後に置く（`bvOfInt_negSucc_mod_of_dvd`, `truncateBits_bvOfInt_negSucc_toNat`）。これにより、カーネルがリテラルの `2^128` から記号的な値を引くことがなくなる。

**6 つの代数的表現転換（エラボレーションや `whnf` が爆発するとき）:**
1. **`prelude` と対象を絞った `Init.*` をインポートする（`~152 MiB` 対 `~473 MiB`）:** ピン留めされた `cargo anneal verify` もリポジトリの理論チェックも、モノリシックな `import Init` を fail-closed で拒否する。`prelude` と、対象を絞った `Init.*` モジュールだけをインポートする（リポジトリの理論ツリーが認めるのは基盤ロックされた `51` モジュールのみ。一方、対象 crate に対するピン留めされた `cargo anneal verify` は、`Init.Data.BitVec.Basic` のように、組み込みのライブラリロックファイルが扱うシステムルートのモジュールも認める）。
2. **クロージャと高階コンビネータを関数脱高階化（defunctionalize）する:** 証明を運ぶ状態の中で捕捉された `fun` クロージャを、小さな帰納的タグと明示的な `eval` 関数に置き換える。これにより、カーネルの単一化が巨大なラムダ項を簡約しなくて済む。
3. **`Prop` 引数ゼロの `@[irreducible]` バリアと、フラットなタプルの `casesOn`:** 大きな部分式を、データ引数のみを取る `@[irreducible]` 定義の背後に包み（データ項の中に証明を隠す `Prop` フィールドを持たせない）、フラットな直積タプルは `.1`/`.2` の連鎖した射影ではなく `casesOn` で分解する。
4. **対数時間の探索とチャンク化されたリスト:** 線形な `List` のインデックス参照や深くネストした更新を、`Anneal.PTree`（パスツリー）または `Anneal.ListChunks` に置き換える。
5. **簡約を積極的に制御する:** `whnf` に深いビットベクタや状態を展開させる代わりに、`rw`/`simp` の前に `Anneal.SpineForce` でスパイン形状を強制する。
6. **純粋な領域を先に持ち上げる:** 算術/ビットベクタの証明書による推論の前に、`Anneal.MirWp`、`Anneal.LoopInv`、`Anneal.BitVec`（Anneal ソースチェックアウト内では未同梱の `Anneal.PureLift` も）で純粋な計算を分離する。

## ステップ 4: Pass-1 の `TrustedBoundary` ルール（リポジトリのチェックアウトのみ）

単体 crate の対象 `proof` モジュール（`TargetRole::Proof`）は、同梱の `Anneal.*` モジュールをインポートして `Expected.claim` を証明するので、このステップは飛ばす。Anneal ソースチェックアウト内で、リポジトリの理論ツリーまたは対応関係ツリー（`SourceRole.theory`）の Pass-1 ライブラリを書くときは、`TrustedBoundary.lean` が次を強制する。
- インポート: `prelude` + 基盤ロックされた `Init.*` + `Trusted.*` + リポジトリの理論モジュール（対応関係ツリーは、システムルートの基盤 `Init.*`/`Std.*`/`Lean.*`、vendored の `lean-miri`、同じ階層の対応関係モジュールも認める）。公理は厳密に `[propext, Quot.sound, Classical.choice]` のみ。`._unsafe_rec` はゼロ。
- 禁止されるタクティク/項目: `omega`, `bv_decide`, `by_cases`, `native_decide`, `decide!`, `rfl'`, `sorry`, `run_tac`, `sleep`, `dbg_trace`, `unhygienic`, `grind`, および `+native`/`+kernel`（`Parser.Tactic.configItem`）。
- 許可される Pass-1 タクティク（`TrustedBoundary.lean` の `allowedTheoryTacticKinds`）:
<!-- pass1-tactic-allowlist:begin -->
  `apply`, `cases`, `change`, `constructor`, `decide`, `dsimp`, `exact`,
  `first`, `induction`, `injection`, `intro`, `left`, `refine`, `revert`,
  `right`, `rw`, `simp`, `subst`, `have`, `let`, `nomatch`, `repeat`, `rfl`,
  `unfold`, `funext`, `<;>`
<!-- pass1-tactic-allowlist:end -->

## ステップ 5: Tabu 検証の崖から脱出する

証明の複雑さが **Lean 対 Rust の LOC 比 `> 15:1`** を超える、または残りのゴールが縮まないまま同じゴールで **2 回の集中したターン**行き詰まった場合:

1. **悪あがきしない。** その場しのぎの `simp` ルールや生のケース分割を足すのをやめる。
2. **ボトルネックを切り分ける:** 失敗している最小のサブ補題を取り出す。または、Rust ヘルパーの抽出・ループの分割・不変条件の書き換えによって MIR WP をきれいに分離できるかを確認する（Rust ヘルパーのリファクタリングは呼び出し側に提案する。`Spec.*` や対象外の Rust ファイルを黙って変更してはならない）。
3. ステップ 3 の新しい表現転換を試す前に、**失敗した探索的な証明の編集をロールバックする**（自分の使い捨ての証明ブランチで `git checkout -- ...`）。
4. `--allow-sorry-in-proof` なしで `Expected.claim` がきれいにエラボレートできたら、**`cargo-anneal`** に戻り、汚染のない最終 Receipt v3 をキャプチャして報告する。

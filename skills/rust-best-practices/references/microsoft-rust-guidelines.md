# Microsoft Pragmatic Rust Guidelines（要約）

出典: https://microsoft.github.io/rust-guidelines/ （バージョン 2026.6、MIT ライセンス）。
`M-` コード付きの 90 のガイドラインで、Rust を大規模に出荷するチーム向けに書かれており、
AI コーディングエージェント向けの章もある。エラー構造体の設計、パニック方針、unsafe 方針、
非同期、ワークスペース構成、性能、エージェントが扱いやすいコードの条件を知りたいときに読む。
「must」のガイドラインは厳守すべき制約で、「should」は判断の余地を残す。文言より趣旨を重んじる。

## 全般

- **M-UPSTREAM-GUIDELINES**: Rust API Guidelines、Style Guide、Design Patterns、UB の
  リファレンスに従う。特に C-CONV、C-GETTER、C-COMMON-TRAITS、C-CTOR（`Default` があっても
  `Foo::new()` を用意する）、C-FEATURE。
- **M-STATIC-VERIFICATION**: コンパイラの lint、clippy、rustfmt、cargo-audit、cargo-hack、
  cargo-udeps、Miri をチェックインの関門にする。`unsafe_op_in_unsafe_fn` や
  `missing_debug_implementations` などの `[lints.rust]`、`priority = -1` の clippy グループ、
  `undocumented_unsafe_blocks`、`allow_attributes_without_reason`、`map_err_ignore` などの
  restriction lint を有効にする。
- **M-LINT-OVERRIDE-EXPECT**: 局所的な上書きには `#[expect(clippy::x, reason = "...")]` を使う。
  果たされなかった `expect` は警告になるので、古くなった抑制を検出できる。`#[allow]` は生成
  コードとマクロにだけ使う。
- **M-PUBLIC-DEBUG**: 公開型には `Debug` を derive する。秘密情報を持つ型は `Debug` を手書き
  し（`UserSecret(...)`）、秘密が出力に現れないことを検証する単体テストを付ける。
- **M-PUBLIC-DISPLAY**: 人が読むための型、特にエラーと文字列ラッパーは `Display` を実装する。
  秘匿の規則は `Debug` と同じ。
- **M-SMALLER-CRATES**: 迷ったら crate を増やして分割する（ビルドが速くなり、循環も避けられる）。
  モジュールを持つ 1 つの `web` crate ではなく、`web_server`、`web_client`、`web_protocols`
  とする。
- **M-WEASEL-WORDS**: `Service`、`Manager`、`Factory` といった接尾辞を使わない。`Bookings` や
  `BookingDispatcher` にする。`Factory` の代わりは `Builder`。破棄は manager ではなく `Drop`
  で行う。繰り返しのインスタンス化には `impl Fn() -> Foo` を受け取る。
- **M-SHORT-NAMES**: 識別子は短い単語を 2 つまでにする。型にモジュール名を埋め込まない
  （`foo::FooId` ではなく `foo::Id`）。
- **M-REGULAR-FN**: 関連関数はインスタンス生成のためのもの。レシーバのない計算は、
  `Database::check_parameters(p)` ではなく自由関数にする。
- **M-DOCUMENTED-MAGIC**: マジック値には、その値を選んだ理由、変更した場合の影響、関係する
  外部システムをコメントで書く。ドキュメントコメント付きの名前付き `const` を優先する。
- **M-LOG-STRUCTURED**: 構造化イベントとメッセージテンプレートを使い、名前は
  `<component>.<operation>.<state>`、属性名は OpenTelemetry に合わせ、PII は伏せる。
  `format!` で事前に整形しない。

## ライブラリ: 相互運用性

- **M-TYPES-SEND**: 公開型と、それが生成する future は `Send` にする。
  `const _: () = assert_send::<Foo>();` で検証する。`.await` をまたいで `Rc` を保持すると
  future が `!Send` になる。
- **M-ESCAPE-HATCHES**: ネイティブハンドルのラッパーは、`pub unsafe fn from_native(..)` と
  `into_native` / `to_native` を提供し、安全性の要件を文書化する。
- **M-DONT-LEAK-TYPES**: 公開 API では標準ライブラリの型を優先する。サードパーティの型は、
  feature フラグ（`serde`）の背後に置くか、大きな利点がある場合に限る。
- **M-FOREIGN-REEXPORTS**: 他の crate の項目を `pub use` しない。利用者はその crate に直接依存
  する。例外は、アンブレラ crate、技術的な分割、隠したマクロのパス。
- **M-IMPL-ASREF**: 所有権が不要なら、引数に `impl AsRef<str>` / `AsRef<Path>` /
  `AsRef<[u8]>` を受け取ってよい。構造体のフィールドは `String`、`PathBuf` で持つ。
- **M-IMPL-RANGEBOUNDS**: `(low, high)` のペアではなく `impl RangeBounds<T>` を受け取り、
  呼び出し側が `1..3`、`1..`、`..` と書けるようにする。
- **M-IMPL-IO**: sans-IO の関数を書く。同期の単発 I/O は `impl Read` / `impl Write` を受け取り、
  ランタイムに依存しない非同期は `futures::io::AsyncRead` を受け取る。

## ライブラリ: 使いやすさ

- **M-SIMPLE-ABSTRACTIONS**: サービス水準の公開型は、入れ子の型パラメータを公開しない。
  `Service<Backend>` は良いが、`Service<Backend<Store>>` は良くない。
- **M-AVOID-WRAPPERS**: `Rc`、`Arc`、`Box`、`RefCell` を公開 API に出さず、`&T`、`&mut T`、`T`
  を使う。スマートポインタは、根本的に必要な場合かベンチマークで裏付けられた場合だけ。
- **M-DI-HIERARCHY**: 具体型を優先し、次に狭いトレイトのジェネリクス、その次に独自の構造体で
  包んだ `dyn Trait`（`DynamicDataAccess(Arc<dyn DataAccess>)`）。C# の `IDatabase` を
  `Rc<dyn Database>` に移植しない。テストダブルは、`Mock(MockCtrl)` バリアントを持つ enum にする。
- **M-ERRORS-CANONICAL-STRUCTS**: エラーは、1 つの大域的な enum ではなく、状況ごとの構造体に
  する。各構造体は `Backtrace`、任意の上流の原因、ヘルパーメソッド
  （`config_file(&self) -> &Path`）を持つ。`ErrorKind` を使うなら非公開にし、`is_io()` のような
  メソッドを公開する。バックトレースは `new()` または `From` で取得する。`Display` は要約、
  バックトレース、原因を出力する。`std::error::Error` を実装する。似た関数の間では 1 つの汎用的な
  エラーを再利用する（`parse_json` と `parse_toml` で `ParseError`）。
- **M-FROM-ERROR**: `?` で変換できるよう `From<Upstream> for Error` を実装する。`map_err` は、
  外部のエラーか、コンテキストを足す場合だけ使う。
- **M-INIT-BUILDER**: 任意の引数が 2 つまでなら固有のコンストラクタ（`new`、`with_a`、
  `with_b`、`with_a_b`）を使う。組み合わせが 4 通り以上になったら `FooBuilder` を使い、
  セッターはフィールド名と同じ名前（`set_x()` ではなく `x()`）、`build()`、`Foo::builder()` を
  用意する。`FooBuilder::new()` は公開しない。必須引数は `deps: impl Into<FooDeps>` で受け取る。
- **M-INIT-CASCADED**: 引数が 4 つ以上のコンストラクタは、意味のある型にまとめる。
  `Deposit::new(account, amount)`。
- **M-SERVICES-CLONE**: 重いサービスは `Arc<Inner>` で安価な `Clone` を実装する。クローン同士は
  状態を共有する。
- **M-ESSENTIAL-FN-INHERENT**: 中核の機能は固有メソッドに置く。トレイト実装はそれに転送する。
  これで呼び出し側はインポートが不要になる。
- **M-BALANCED-MODULES**: 重要な項目は crate のルートに置き、残りは種類（`traits`、`errors`）
  ではなく用途（`account`、`network`）でまとめる。
- **M-NO-PRELUDE**: プレリュードや `use foo::*` の対象を作らない。代わりにモジュール設計を直す。
- **M-PARAMETER-CONSISTENCY**: 共通の引数はどこでも同じ順序にする。呼び出し固有のものを先に、
  どこにでもあるもの（`&logger`）を最後に、クロージャはその後ろで、1 つまで。
- **M-COLLECTION-TRAITS**: 独自コレクションは `Iter`、`IterMut`、`IntoIter`、`iter()` /
  `iter_mut()`、所有版と借用版の `IntoIterator`、`FromIterator`、`Extend`、該当する場合は
  `DoubleEndedIterator` / `ExactSizeIterator` を提供する。`size_hint()` は正確にする。
- **M-ASYNC-FN**: `fn foo() -> impl Future` より `async fn foo() -> Result<T, E>` を使う。
  明示的な形は、トレイト内か、ホットな関数（M-ASYNC-STACK-SIZE）でだけ使う。

## ライブラリ: 耐障害性

- **M-AVOID-STATICS**: 一貫した値が重要な場面では、static とスレッドローカルを避ける。
  semver 非互換の 2 つの crate のコピーは、別々の static を持つ。
- **M-BUILD-RESULT**: ビルダーのセッターは失敗しない。フィールド間の検査を含む検証は
  `build() -> Result<_, _>` で行う。
- **M-INTEGRATION-TESTS**: 公開 API だけを使うテストは `tests/` に置く。どちらでも書けるなら、
  結合テストを優先する。
- **M-LOG-NOT-PRINT**: 本番コードは `println!` / `dbg!` ではなくテレメトリのフレームワークを
  使う。UI を標準出力に書く CLI だけは例外。
- **M-MOCKABLE-SYSCALLS**: ファイル、ネットワーク、時計、エントロピー、その他の非決定的な I/O
  を行う型は、モック可能にする。`test-util` の背後に `new_mocked() -> (Self, MockCtrl)` を
  用意する。I/O を行う `Default` は提供しない。
- **M-NO-GLOB-REEXPORTS**: 再エクスポートは個別に行う（`pub use foo::{A, B, C};`）。グロブが
  許されるのは、`cfg(target_os)` で選択されるプラットフォーム HAL モジュールだけ。
- **M-STRONG-TYPES**: 最も強い標準ライブラリの型を使う（OS のデータには `PathBuf` / `Path`）。
  API の境界では、単なる数値は単なる数値のままにする。そこで `NonZero` や `Saturating` を
  使わない。
- **M-STRONG-TYPES-GUARD**: 不変条件（月は 1..=12）を表す newtype は、`Result` を返す失敗しうる
  コンストラクタでそれを強制する。パニックする `const fn new` は許される。失敗しない `From` は
  実装せず、`TryFrom` / `FromStr` を使う。
- **M-TEST-UTIL**: モック、機微データの検査、安全性の上書き、偽データ生成器は、単一の
  `test-util` feature の背後に置く。

## ライブラリ: ビルド

- **M-OOBE**: プラットフォーム固有でない crate は、cargo と rustc だけで、追加ツールも環境変数も
  なしに、すべての Tier 1 ターゲットでビルドできること。コード生成は公開時に実行し、
  出力を crate に含めて配布する。
- **M-SYS-CRATES**: `-sys` crate は `build.rs` から `cc` crate でネイティブコードをビルドし、
  検証可能な上流ソース（URL とハッシュ）を埋め込み、任意のツールは任意にし、bindgen の出力は
  事前生成し、静的リンクと `libloading` による動的リンクの両方をサポートする。
- **M-FEATURES-ADDITIVE**: feature の任意の組み合わせがコンパイルできること。`std` feature を
  使い、`no-std` は使わない。feature が公開項目を削除したり変更したりしてはならない
  （`#[non_exhaustive]` な enum のバリアントを追加するのは構わない）。

## マクロ

- **M-MACRO-LAST-RESORT**: マクロは、言語で実現できない場合にだけ使う。マクロは不透明で、
  コンパイルが遅く、エディションをまたぐと壊れやすい。
- **M-EXAMPLE-OVER-PROC**: `macro_rules!` で足りるなら proc マクロより `macro_rules!` を使う。
- **M-MACROS-DONT-LIE**: マクロは、型の種類を変えたり、関数のシグネチャを変えたり、`async` を
  追加・削除したりしてはならない。
- **M-MACRO-MAIN-CRATE**: `foo`（再エクスポート）、`foo_proc`（ファサード）、`foo_proc_impl`
  （ロジックとテスト）という構成にする。名前を変更したインポートはサポートしない。
- **M-MACRO-VERSION-PIN**: 対になるマクロ crate は `=x.y.z` で固定し、同時に公開する。
- **M-MACRO-HELPERS**: 生成コードは、隠した
  `#[doc(hidden)] pub mod _private { pub use ::bar::Bar; }` を通してサードパーティの項目に到達する。
- **M-PROC-IMPL**: proc マクロ crate は、ロジックとスナップショットテスト（`insta`）を持つ通常の
  ライブラリ crate への薄いシムにする。エラーメッセージには `trybuild` テストを使う。
- **M-PROC-IMPLIED-ITEMS**: マクロは、隠れた、あるいは余分な公開型を生成しない（Rocket 方式の
  関数と構造体の組のハンドラは除く）。

## アプリケーション

- **M-APP-ERROR**: アプリケーションと単一アプリの crate は `anyhow`、`eyre` などを使ってよい。
  ライブラリは M-ERRORS-CANONICAL-STRUCTS に従う。アプリレベルのエラー型を複数混在させない。
- **M-MIMALLOC-APPS**: アプリケーションは `#[global_allocator]` に `mimalloc` を設定する
  （最大 25% の改善が報告されている）。
- **M-TARGET-CPU**: サーバーアプリは、デプロイ環境が保証する最高の `target-cpu` でコンパイル
  する（`.cargo/config.toml` 経由で `x86-64-v3`）。ライブラリはこれを気にしない。

## FFI

- **M-FFI-NAMING**: `-sys` crate は C ライブラリをインポートし、`-ffi` crate は Rust を C 風の
  ライブラリとしてエクスポートする。
- **M-FFI-TRANSLATES**: ビジネスロジックは安全なコア crate に置き、`-ffi` crate は型と
  シグネチャの変換だけを行う。コアの型に `repr(C)` のポインタフィールドを持たせない。
- **M-ISOLATE-DLL-STATE**: DLL の境界をまたいで共有するのは、移植可能なデータだけにする。
  static、スレッドローカル、`TypeId`、移植不可能なデータへのポインタを持たない `#[repr(C)]` の型。

## 正しさ

- **M-UNSAFE**: `unsafe` は、新しい抽象化、ベンチマークで裏付けられた性能上の必要、FFI や
  プラットフォーム呼び出しにだけ使う。禁止事項は、`transmute` による enum のキャスト、境界を
  回避するための `unsafe impl Send`、ライフタイムを回避するための `transmute`。使用ごとに平易な
  文章で安全性の根拠を書く。新しい抽象化は敵対的なコードでテストし、Miri を通す。
- **M-UNSAFE-IMPLIES-UB**: 関数やトレイトを `unsafe` にするのは、誤用が未定義動作を招く場合だけ
  で、単に危険な操作（`delete_database()`）には付けない。
- **M-UNSOUND**: 安全な呼び出しの組み合わせで UB を起こせる安全な関数は、健全でない。
  健全でない抽象化は決して許されない。カプセル化できないなら `unsafe fn` を公開し、契約を
  文書化する。健全性の境界はモジュールの境界である。
- **M-PANIC-IS-STOP**: パニックは例外ではない。パニックは、プログラムがいますぐ停止すべき
  ことを意味する。エラーの報告にパニックを使ったり、捕捉されることを当てにしたりしない。
  有効な用途は、プログラミングエラー（`expect("must never happen")`）、const コンテキスト、
  利用者が求めた unwrap 系メソッド、汚染されたロックの `unwrap()`。それでもコードは最低限の
  パニック安全性を保つこと。
- **M-PANIC-ON-BUG**: 検出したバグと契約違反は、ライブラリでもアプリケーションでもパニック
  させる。呼び出し側が対処できない `Error` を返さない。失敗しうる入力は `Result` を返す
  （`parse_uri(&str) -> Result<Uri, ParseError>`）。不正な状態を表現できない型を優先する。
- **M-PANIC-CONTINUATION**: `catch_unwind` は最後の手段。ライブラリは捕捉して継続しない。
  サーバーはリクエストごとに捕捉してよいが、その場合は制御された再起動を促すこと。
- **M-PANIC-MESSAGE**: 意図的なパニック（`panic!`、`assert!`、`unreachable!`、`todo!`）には、
  関連する値を含むメッセージを付ける:
  `assert!(buf.len() >= HEADER_SIZE, "buffer too small: got {} bytes", buf.len())`。

## 性能

- **M-HOTPATH**: crate が性能に関わるかどうかを早い段階で決める。関わるなら、ホットパスを見つけて
  ベンチマークし（criterion か divan）、定期的にプロファイルし、ホットスポットを文書化する。
- **M-THROUGHPUT**: CPU サイクルあたりの処理項目数を最適化する。バッチ API を使い、ホットな
  スピンや、バッチ化できるのに項目ごとに行う処理を避ける。
- **M-YIELD-POINTS**: CPU を長く使う非同期の処理は、おおよそ 10 から 100 マイクロ秒ごとに
  `yield_now().await` で譲る。
- **M-MEM-REUSE**: バッファは呼び出し側が所有して再利用できるようにする。便利な `get(id)` と
  並べて `get_in(id, &mut value)` を用意し、`clear()` も提供する。深い呼び出しスタックには
  アリーナを使う。
- **M-LOG-OVERHEAD**: ホットな内側のループにテレメトリを入れない。イベントごとの `format!` も
  しない。
- **M-AVOID-INDIRECTION**: ホットな型に `Arc` の層を重ねない。ホットでキャッシュ可能なフィールド
  （`enabled: bool`）は、所有する構造体に引き上げる。
- **M-BOX-DST**: 頻繁に生成され、不変で、利用者から見えないシーケンスには、`Vec` / `String`
  ではなく `Box<[T]>`、`Box<str>`、`Arc<str>` を使う。
- **M-SHRINK-TO-FIT**: 容量を予約せずに構築した、長く生きる伸長可能なコレクションには
  `shrink_to_fit()` を呼ぶ。
- **M-FAST-HASHER**: 信頼できる内部のキーには `foldhash` か `FxHash`、信頼できない入力には
  デフォルトのハッシャーを使う。
- **M-INITIAL-CAPACITY**: サイズが分かっているときは `with_capacity` を使う。push のループより
  `collect()` を使う。
- **M-ASYNC-STACK-SIZE**: ホットな future のサイズをテストで `size_of_val` により追跡する。
  `.await` をまたいで保持する状態を縮める。準備処理を async ブロックの外に出す。

## プロジェクト

- **M-CARGO-WORKSPACE**: メタデータ、バージョン、lint を `[workspace.dependencies]` と
  `[workspace.lints]` で共有し、ワークスペースの依存定義には `default-features = false` を付ける。
- **M-CRATES-FLAT-FOLDER**: ワークスペースの `Cargo.toml` は 1 つにし、crate は `crates/` の下に
  兄弟として置く。他の crate やその `src/` の中に入れ子にしない。
- **M-CRATES-IN-WORKSPACE**: すべての crate をワークスペースのメンバーにし、兄弟は
  `sibling.workspace = true` で参照する。
- **M-LATEST-EDITION**: 新しい crate は最新の安定エディション（2024 以降）を使う。
- **M-MSRV**: 作成時にサポートする最小の Rust バージョンを設定し、引き上げはマイナーリリースで
  慎重に行う。

## ドキュメント

- **M-CANONICAL-DOCS**: 公開項目には、1 行の要約、詳細な説明、続いて該当するものを
  `# Examples`、`# Errors`、`# Panics`、`# Safety`（`unsafe fn` では必須）、`# Abort` の順で付ける。
  引数は表ではなく文章で説明する。
- **M-DOC-INLINE**: crate 内部の項目の `pub use` には `#[doc(inline)]` を付ける。標準ライブラリや
  サードパーティの型には付けない。
- **M-FIRST-DOC-SENTENCE**: 最初の文は 1 行で、約 15 語にする。これがモジュールの要約になる。
- **M-MODULE-DOCS**: すべての公開モジュールに `//!` のドキュメントを付ける。内容、使うべき
  場面、例、観測できる副作用を書く。

## AI（エージェント向け）

- **M-DESIGN-FOR-AI**: 人間にとって使いやすい API は、エージェントにとっても使いやすい。
  イディオムに沿った設計、すべてのモジュールと公開項目への十分なドキュメント、そのまま使える
  例、強い型、フェイクやモックでテストできる API、観測可能な振る舞いの十分なカバレッジ。
  コンパイラの検査が、エージェントの限られた理解を補う。
- **M-NO-META-DESIGN-DOCUMENTATION**: crate やモジュールのドキュメントに、設計日誌、「なぜ X を
  選んだか」の論考、エージェントの自己報告の表（`Rule | Applied | Where` の一覧）を書かない。
  最終的な状態を文書化する。恒久的なアーキテクチャ上の目標を書く README の節は構わない。
- **M-RUST-SHAPED**: C#、Java、C++ から移植するときは、構成要素を 1 対 1 に翻訳しない。ドメイン
  ロジックは保ち、エラー、タスク、所有権、トレイトには Rust のイディオムを使う。
  `throw_if_null()` は問題の兆候である。
- **M-SINGLE-ITEM-PATH**: 公開項目のパスは 1 つにする。`pub mod db { pub struct Connection; }` と
  `pub use db::Connection;` を併用しない。エージェントは、リファクタリングで設計し直す代わりに
  再エクスポートを足しがちである。`pub(crate) mod` と単一の `pub use` の組み合わせは構わない。
- **M-TAUTOLOGICAL-TESTS**: 定数を繰り返すだけのテストや、実装の分岐を写すだけのテスト
  （`assert_eq!(CHECKPOINTS, [0, 90, 180, 270])`）を書かない。性質をテストする。等間隔、単調性、
  ラウンドトリップなど。

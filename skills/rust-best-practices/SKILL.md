---
name: rust-best-practices
description: >-
  イディオマティックで堅牢、保守しやすい Rust を書く（Write idiomatic, robust, maintainable Rust）。
  Rust コードを書く・レビューする・リファクタリングする・デバッグする・説明するときは必ずこのスキルを使う
  （new crates, modules, functions, structs, traits, error types, async code, unsafe or FFI code,
  Cargo.toml, tests, rustdoc）。Rust、cargo、crates、.rs ファイル、borrow checker、lifetimes、traits、
  clippy、rustfmt のいずれかに触れられたら、ユーザーが「ベストプラクティス」や「イディオマティック」な
  コードを求めていなくても発火する（Trigger on any mention of Rust, cargo, crates, .rs files, the borrow
  checker, lifetimes, traits, clippy, or rustfmt）。Google Rust Style Guide、Rust API Guidelines、
  Effective Rust、Rust Design Patterns、Microsoft の Pragmatic Rust Guidelines を統合した内容。
---

# Rust ベストプラクティス

5 つの Rust スタイル・設計ガイドを凝縮したもので、それぞれのダイジェストは `references/` にある。ガイド同士が食い違う場合は、このファイルがどれに従うか、およびその理由を示す。

## 1. 心構え

- **Rust らしいコードを書く。** C++、Java、C#、Python の構文をそのまま移植しない。エラーは `Result`、リソースは所有権（ownership）と `Drop`、多態性はトレイト（trait）と enum、null 許容性は `Option` で表す。継承風のトリック（「基底」構造体への `Deref`、`Manager`/`Factory` 型、`throw_if_null` ヘルパー）は匂い（smell）である。
- **不正な状態を表現できないようにする。** 不変条件（invariant）を型に押し込む。bool フラグや「Y のとき X でなければならない」というコメントの代わりに enum を、単位や ID には newtype を、一度だけ検証する失敗しうるコンストラクタを使う。そうすれば、コメントが求めるだけのことをコンパイラが強制する。
- **アプリケーションコードはライブラリコードではない。** ライブラリコード（外部ユーザーがいるもの全般）は、以下の API 設計ルールに厳密に従う。アプリケーションコードは単純さと直接性を優先する。具象型、`impl Into<String>` パラメータではなく `String` か `&str`、`anyhow` 流のエラー、`Vec` の戻り値を使い、投機的な一般化はしない。
- **ツールに任せる。** フォーマットは rustfmt、イディオムのチェックは clippy、メモリ安全性はコンパイラの担当である。注意は設計に使う。

## 2. コードを返す前に

次を実行し、報告されたものはすべて直す。

```bash
cargo fmt
cargo clippy --all-targets --all-features -- -D warnings
cargo test
cargo doc --no-deps   # ライブラリ: 壊れたドキュメントリンクとドキュメント漏れを検出する
```

- lint は黙らせずに直す。ある項目に対して lint が本当に誤っている場合は、最も狭い項目に `#[expect(clippy::name, reason = "...")]` を付ける。`expect` は lint が発火しなくなると警告を出すので、古くなった抑制が片付く。`#[allow]` は生成コードかマクロ出力でのみ使う。
- ソースに `#![deny(warnings)]` を書いてはならない。新しいツールチェーンが警告を増やし、ビルドが壊れる。警告をエラー扱いにするのは CI で `cargo clippy -- -D warnings` として行う。
- lint は `Cargo.toml`（`[lints]` または `[workspace.lints]`）で一度だけ設定し、crate 属性を散らかさない。プロジェクトに設定がなければ、https://github.com/morganlinton/BeautifulRust; の `lints/lints.toml` と `lints/clippy.toml` を提案する。その中の抑制用 lint には `rust-version` 1.81 以降が必要である。

## 3. 所有権と借用

**一意の所有権を優先する。** `Rc`/`Arc` は共有所有権が設計の一部である場合にだけ、`RefCell`/`Mutex` は内部可変性（interior mutability）が設計の一部である場合にだけ使う。これらは失敗ではないが、検査をコンパイル時から実行時に移すので、意図して使う。

**借用チェッカーの文句を止めるために clone しない。** 借用を終わらせるためだけの clone は、後の変更が失われる黙ったコピーを生む。まず次を、おおよそこの順に試す。

1. 名前付きの `let` で一時値を延命するか、ブロックで借用を短くする。
2. 長い式を型付きの中間値に分け、失敗しているステップが見えるようにする。
3. `&mut self` からフィールドを clone する代わりに、`std::mem::take`（`Default` が必要）、`std::mem::replace`、`Option::take` で取り出す（ムーブ）。
4. 大きな構造体を小さな構造体に分け、互いに素なフィールドを別々に借用できるようにする。コンパイラは 1 つの関数内では互いに素なフィールドの借用を追跡するが、メソッド呼び出しをまたぐと追跡しない。
5. 小さく不変なデータは意図して clone し、自明でなければコメントでそう述べる。
6. 所有する `Vec` へのインデックス、または `Weak` で後方ポインタを持つ `Rc<RefCell<_>>` は最後の手段にする。自己参照構造体は避ける。

```rust
// clone せずに &mut enum から取り出す。
fn a_to_b(e: &mut MyEnum) {
    if let MyEnum::A { name, x: 0 } = e {
        *e = MyEnum::B { name: std::mem::take(name) };
    }
}
```

**最も一般的な借用型を受け取る。** `&String` ではなく `&str`、`&Vec<T>` ではなく `&[T]`、`&Box<T>` ではなく `&T`、`&Option<T>` ではなく `Option<&T>`。そうすれば Deref 型強制により、呼び出し側は所有値、借用、リテラルのどれでも渡せる。パス、文字列、バイトバッファを読むだけなら、パラメータに `impl AsRef<Path>` / `impl AsRef<str>` / `impl AsRef<[u8]>` を使ってよい（構造体のフィールドには使わない。`PathBuf` と `String` を保持する）。反復するだけのライブラリコードは `impl IntoIterator<Item = T>` を受け取るべきで、アプリケーションコードは単に `&[T]` を受け取ってよい。

**所有権は必要なときだけ取り、取るなら値で取る。** 関数が引数を保存または消費するなら、`&T` と内部の `.clone()` ではなく `T` を取る。読むだけなら `&T`、その場で変更するなら `&mut T` を取る。複数の値は `&mut` の出力引数ではなく、タプルか構造体で返す（`Read::read` のように、呼び出し側が所有するバッファを再利用する場合は例外）。

**構造体では所有データを優先する。** `&'a T` を保持する構造体は、すべてのコンテナにライフタイム（lifetime）を押し付ける。`String` や `Vec<u8>` を所有するほうが通常は単純で、ボトルネックになることはまれである。型がライフタイムを持つ場合は、説明的な名前（`'src`、`'conn`）を付ける。単純な関数では `'_` と `'a` でよい。

**セットアップ後は凍結する。** `let mut` で組み立て、その後 `let data = data;` と再束縛して、後続のコードが誤って変更できないようにする。

**`Rc`、`Arc`、`Box`、`RefCell` を公開シグネチャに出さない。** `&T`、`&mut T`、`T` を取り、所有の仕方は呼び出し側に決めさせる。共有が必要なサービスは、内部で状態を `Arc<Inner>` に包んで安価な `Clone` を実装する。

## 4. 型と API 設計

### 命名

| 項目 | ケース | 備考 |
|---|---|---|
| 型、トレイト、enum バリアント | `UpperCamelCase` | 頭字語は 1 語として扱う: `Uuid`, `HttpClient` |
| 関数、メソッド、モジュール、ローカル変数 | `snake_case` | |
| 定数、static | `SCREAMING_SNAKE_CASE` | |
| 型パラメータ | 短く、主なバウンドから決める | `T`, `R: Read`, `W: Write` |
| ライフタイム | 短い小文字 | 型に付くときは説明的にする |

- ゲッターに `get_` を付けない: `fn len(&self)`, `fn name(&self) -> &str`, `fn name_mut(&mut self)`。素の `get` は、取得対象が 1 つに決まる場合（`Cell::get`）にだけ使う。関連: `set_foo(T)`, `take_foo()`, クロージャでアクセスする `with_foo(|f| ..)`, 検査付きアクセサに対する unsafe の `_unchecked` 兄弟。
- 変換のプレフィックスはコストと所有権を示す: `as_`（無コスト、借用から借用）、`to_`（高コスト、借用から所有、または借用から借用）、`into_`（`self` を消費する）。`mut` は型の順序に置く: `as_slice_mut` ではなく `as_mut_slice`。
- コンストラクタ: `new`（主要）、`with_capacity` / `new_with_foo`（バリアント）、`try_new`（失敗しうる）、`from_foo`（変換。重要なものは `From` 実装と対にする）。I/O リソースはドメインの動詞を使う: `File::open`, `TcpStream::connect`。
- `iter` / `iter_mut` / `into_iter` の戻り値の型は `Iter` / `IterMut` / `IntoIter` と名付ける。`keys()` は `Keys` を返す。
- エラー型は動詞・目的語・エラーの順に読む: `BoolParseError` ではなく `ParseBoolError`。
- ぼかし語の接尾辞 `Service`、`Manager`、`Factory`、`Helper`、`Util` を避ける。そのものが何であるかを名前にする（`Bookings`、`Dispatcher`、`FooBuilder`）。型にモジュール名を繰り返さない（`foo::FooId` ではなく `foo::Id`）。部外者が知らない略語は避ける。
- `len()` を実装するなら `is_empty()` も実装する。
- feature 名は素の名前にする: `std`、`serde`、`alloc`。`use-std` や `no-std` は使わない。

### 型でドメインをモデル化する

- 意味上の区別には **newtype** を使う: `struct Miles(f64)` と `struct Kilometers(f64)` は混ぜられないが、型エイリアスは混ぜられる。レイアウトが重要な場合は `#[repr(transparent)]` を付け、必要なトレイトは derive または転送する（`derive_more` で定型コードを減らせる）。不変条件を符号化する newtype（`Month`）は、失敗しうるコンストラクタ（`TryFrom`、`FromStr`、`try_new`）で検証し、生の型からの失敗しない `From` は提供しない。
- **公開または共有のシグネチャに `bool` パラメータを置かない。** `report(true)` は呼び出し側で読めず、3 つ目のモードにも拡張できない。2 バリアントの enum（`Verbosity::Summary`、`Verbosity::Full`）か 2 つのメソッド（`report()`、`report_verbose()`）を使う: `Widget::new(true, false)` ではなく `Widget::new(Size::Small, Shape::Round)`。唯一の例外は、呼び出し箇所が数行しか離れていないプライベートなヘルパーである。リファクタリングでは、既存の `bool` パラメータは取り除くべき匂いの 1 つであり、維持すべき細部ではない。
- **タプルより名前付きフィールド。** ただし単一フィールドの newtype とごく局所的なコードは除く。
- **不在には `Option` を使い、`-1` や `""` のような番兵値は使わない。** 「Y が設定されているときだけ X が意味を持つ」の代わりに、**データを持つ enum** を使う。
- **最も強い std 型を使う:** パスには `PathBuf` / `&Path`、期間には `Duration`、`NonZeroU32` は内部でのみ（API 境界では素の整数にする）。
- **独立したフラグ**には `bitflags` crate を使う。enum はちょうど 1 つの選択をモデル化する。

### 標準トレイトを積極的に derive・実装する

下流の crate は、あなたの型に std のトレイトを追加できない（孤児ルール）ので、あなたが実装しなければならない。すべてのフィールドが対応しているときは derive する: `Debug`（すべての公開型に。秘密を伏せるには手書きする）、`Clone`（一意なリソースと鍵素材を除く）、`Copy`（コンパイラが黙ってコピーするので、ビット単位でコピーできる小さな型だけ）、`PartialEq` / `Eq`、`PartialOrd` / `Ord`（全順序が存在するのに `Ord` なしで `PartialOrd` を出してはならない）、`Hash`（`Eq` と整合させる）、`Default`。読まれることを意図したもの（エラー型、文字列的なラッパー）には `Display` を実装する。純粋な関数と、エラーや遅延値のように破棄するとバグになる型には `#[must_use]` を付ける。

`From` / `TryFrom` を実装し、`Into` / `TryInto` は直接実装しない（blanket 実装が提供する）。情報が失われるキャストを黙って許す `as` より、`from` / `into` を優先する。場当たり的な `from_str` メソッドではなく `FromStr` を、コレクションには `FromIterator` と `Extend` を、`IntoIterator` は所有形と借用形の両方に実装する。`Deref` はスマートポインタ（smart pointer）と所有コレクション（`Vec<T>` から `[T]`）にだけ実装し、継承の真似には使わない。演算子のオーバーロードは数学的な意味でのみ行う。

導出可能なトレイト境界（trait bound）を構造体の定義に付けない: `struct Bad<T: Clone + Debug>` ではなく `#[derive(Clone)] struct Good<T>`。境界は、それを必要とする `impl` ブロックに置く。

`Ord` を手書きするなら、`PartialEq`、`PartialOrd`、`Hash` もそれと一致するように手書きする（同じフィールドを比較し、同じフィールドを無視する）。導出した `PartialEq` をカスタムの `Ord` と並べると std の契約を破り、`BTreeMap` や `sort`/`dedup` で誤動作する。等価性がどのフィールドを無視するかはドキュメントに書く。

### コンストラクタ、ビルダー、デフォルト

- `Default` があっても `new()` を提供し、両者を一致させる（一方が他方に委譲する）。呼び出し側が `..Default::default()` と書けるように `Default` を derive または実装する。公開フィールドを持つオプションの寄せ集め構造体には、常に `Default` を持たせる。
- オプションのパラメータが 2 つまでなら、固有のコンストラクタ（`new`、`with_a`、`with_b`）を使う。それを超える場合、または構築が検証や副作用を伴う場合は、ビルダーを追加する: `Foo::builder()` が `FooBuilder` を返し、セッターはフィールド名で命名し（`set_timeout` ではなく `timeout(d)`）失敗せず、`build() -> Result<Foo, Error>` がフィールド間のチェックを含むすべての検証を行う。`build` が値をムーブして取り出す必要がない限り、消費しないセッター（`&mut self -> &mut Self`）を優先する。
- バラバラの引数が 4 つ以上あるコンストラクタは、意味のある型にまとめる: 4 つの `&str` / `u64` パラメータではなく `Deposit::new(account, amount)`。

### 可視性と進化

- デフォルトはプライベート。構造体が受動的な C 風データでない限り、フィールドはプライベートのままにする。`pub` の前に `pub(crate)` や `pub(super)` に広げる。後から項目をより公開するのは非破壊だが、逆は破壊的であり、`pub` な項目はすべて約束である。
- crate 境界を越える公開 enum と公開フィールドを持つ構造体には、集合が安定したオントロジーでない限り `#[non_exhaustive]` を付ける。それをマッチするときは、扱うバリアントを列挙し、ワイルドカードアームを追加する。
- 下流で実装されたくないトレイトは封印（seal）し、ドキュメントにそう書く:

  ```rust
  pub trait TheTrait: private::Sealed { /* ... */ }
  mod private {
      pub trait Sealed {}
      impl Sealed for usize {}
  }
  ```

- ライブラリコードは、返すためだけに collect した `Vec` ではなく、イテレータを返す。`impl
  Iterator<Item = T>`（内部 API）または newtype（安定を保つ必要がある公開 API）の背後に置く。
- 公開項目は、ちょうど 1 つのパスで公開する。アンブレラ crate でない限り、他の crate の項目を `pub use` しない。サードパーティの型を公開 API に漏らさない。`serde` の実装は `serde` という名前の feature の背後に置く。依存先の型を出さざるをえない場合は、呼び出し側が対応するバージョンを名指しできるように再エクスポートする。
- 関数を `const` にするのは、`const` のままであり続ける場合だけにする。非公開と考える失敗モードを固定してしまう `ErrorKind` enum やその他の内部を公開しない。

### トレイトとジェネリクス（generics）

- トレイトを定義するのは、ジェネリックプログラミング（`T: Trait`、`impl Trait`、`dyn Trait`）または拡張トレイト（`FooExt`）のためだけにする。コードの整理のためだけにトレイトを使わない。本質的な機能は固有メソッドに置き、トレイト実装はそれに転送させる。そうすれば呼び出し側はインポート不要になる。
- 優先順は、具象型、ジェネリクス（`T: Trait`、`impl Trait`）、`dyn Trait`（できれば自前の構造体で包む: `struct DynStore(Arc<dyn Store>)`）。ジェネリクスは静的ディスパッチとインライン化をもたらし、トレイトオブジェクトは異種コレクションと小さなバイナリをもたらす。サービスレベルの型でジェネリクスをネストしない（`Service<Backend>` はよいが、`Service<Backend<Store>>` はよくない）。
- トレイトがオブジェクト安全（object-safe）である必要があるかは早めに決める。ジェネリックなメソッドや、レシーバ以外の `Self` はオブジェクト安全性を壊す。そのようなメソッドは `where Self: Sized` で除外する。
- 必須のトレイトメソッドは最小限にし、それらから導出できるものにはすべてデフォルト実装を提供する（`Iterator` が `next` からそうしているように）。
- 関数に明確なレシーバがあるなら、メソッドにする。レシーバのない計算は、`Database::check(params)` ではなく自由関数にする。関連関数は構築のためのものである。
- クロージャ: 通用する最も一般的なバウンドを使い（1 回だけ呼ぶなら `FnOnce`、変更するなら `FnMut`、それ以外は `Fn`）、素の `fn` ポインタより `Fn*` バウンドを優先する。クロージャのパラメータは最後に置き、2 つ以上取らない。
- パラメータの順序は crate 全体で一貫させる。呼び出し固有のものを先に、遍在するコンテキスト（ロガー、アロケータ）を最後にする。
- マクロは、関数、ジェネリクス、トレイトではできない場合にだけ使う。プロシージャルマクロより `macro_rules!` を優先し、マクロの入力は生成される出力に似せ、マクロが型の種類や関数のシグネチャを変えないようにする。

### 他人のコードのリファクタリング

- 依頼が対象にしている匂いは、安いものだけでなくすべて直す: 借用チェッカーを満足させるだけの clone、`&String` / `&Vec<T>` パラメータ、失敗しうる経路での `unwrap`、シグネチャ中の `Rc<RefCell<_>>`、`get_` ゲッター、`bool` パラメータ、`+` による文字列連結、`#![deny(warnings)]`、`Error` を実装しないエラー型、出力における非決定的な `HashMap` の反復。
- 変更自体が目的でない限り、公開された振る舞いは同一に保つ。同じ操作、同じ成功と失敗の意味論、同じ出力バイト列である。パニック（panic）を `Err` に変えるのは、呼び出し側が望む変更である。エラーバリアントの削除、derive の削除、コンストラクタが取るものの変更はそうではない。シグネチャを変えざるをえない場合は、変更一覧に変更前と変更後を示し、理由を述べる。
- 理解できない癖は、黙って「直す」のではなく、残してフラグを立てる。
- モジュールにテストがない場合は、触る前に現在の振る舞いをいくつかのテストで固定する。

## 5. エラーとパニック

契約によって仕組みを選ぶ。

| 状況 | 使うもの |
|---|---|
| 不在が普通（`first()`、`checked_add`） | `Option<T>` |
| 呼び出し側が何が悪かったかを知る必要があるかもしれない | `Result<T, E>` |
| 自分のコード内のバグまたは不変条件の違反 | `panic!` / `assert!` / `expect("why")` |

**パニックは例外ではない。** パニックは「今すぐ止まれ」を意味する。不正な入力を報告するために使ってはならず、制御フローに `catch_unwind` を頼ってはならず（`panic = "abort"` では何もせず、状態を不整合のまま残しうる）、ライブラリ内でパニックを捕捉して続行してはならない。パニックする便利 API が正当化される場合は、失敗しうる API と対にし（`v[i]` / `v.get(i)`、`new` / `try_new`）、`# Panics` に文書化する。

**意図的なパニックにはすべて、関連する値を含むメッセージを付ける:** `assert!(buf.len() >= HEADER, "buffer too small: {} bytes", buf.len())`、`expect("config is loaded before workers start")`。`unwrap()` より `expect("reason")` を優先する。条件を言い換えただけのものをメッセージにしない。

**確認してから unwrap するのではなく、パターンマッチする:** `if let Some(v) = opt { .. }` または `let Some(v) = opt else { return .. };` を使い、`if opt.is_some() { opt.unwrap() }` は使わない。

**ロックのポイズニングは致命的:** `.lock().expect("lock poisoned")`。`into_inner` で回復しない。

**ライブラリのエラー型**（公開 `Result` のあらゆる `E`）:

- `std::error::Error`（`Debug` + `Display` が必要）を実装し、`Send + Sync + 'static` にし、ラップした原因に対して `source()` を実装する。ライブラリの公開エラー型として `()`、`String`、`Box<dyn Error>` を使ってはならない。
- `Display` のメッセージは小文字で簡潔にし、末尾に句読点を付けない: `"invalid header length"`。
- `?` が変換できるように `From<Upstream>` を実装する。`map_err` は外部のエラーの場合か、文脈を足す場合にだけ使う。
- 健全な形は 2 つある。原因ごとに 1 バリアントを持つ enum（`thiserror` がうまく生成する）、または、状況ごとに構造体を作り、プライベートな `kind` と `is_xxx()` やアクセサメソッドを持たせる形である。どちらの場合も、crate 内のすべての失敗モードを列挙する crate 全体で 1 つの enum を作らず、呼び出し側が対処できない詳細を公開しない。
- 失敗しうる関数が引数を消費する場合は、呼び出し側が clone せずに再試行できるように、それをエラーの中に入れて返す（`FromUtf8Error::into_bytes`）。
- `anyhow::Error` をライブラリの公開 API に出さない。

**アプリケーションのエラー処理:** `.context("opening config")` を付けた `anyhow` か `eyre` が適切な道具である。エラー型はアプリ全体で 1 つにし、複数にしない。`main` は `Result<(), anyhow::Error>` を返してよい。

**デストラクタは失敗せず、パニックせず、ブロックしない。** 失敗しうる後始末には `close(self) -> Result<()>` を提供し、`Drop` にはベストエフォートの後片付けをさせる。

**失敗モードを文書化する:** あらゆる `Result` に `# Errors`、到達可能なパニックに `# Panics`、すべての `unsafe fn` に `# Safety`。

## 6. 日常のイディオム

- パイプラインが短く、上から下へ読める場合は、手書きのループより**イテレータ**を使う: `values.iter().filter(..).map(..).collect()`、`.any()`、`.sum()`、`.fold()`。失敗しうるステップは `Result<Vec<_>, E>` に collect して `?` を適用する。本体が大きい、複数の仕事をする、早期 return が不格好になる場合は、明示的な `for` ループを残す。長いチェーンは `for` のヘッダに書かず、名前付き変数に束縛する。また `.for_each(|x| ..)` より `for x in it` を優先する。
- `match` より明快な場合は **`Option` / `Result` のコンビネータ**（`map`、`and_then`、`ok_or_else`、`unwrap_or_else`、`as_ref`、`as_deref`）を使い、そうでなければ `match` を使う。
- 連結や置換には、`+` の連鎖や `str::replace` ではなく、インライン引数付きの **`format!` / `write!`**（`format!("{name}: {count}")`）を使う。ホットパスでは既存のバッファに `write!` する。
- **推論が意図を隠す場所では型を明示する:** `.into()`、`.parse()`、`.collect()`、複雑なイテレータの結果。ターボフィッシュより `let x: Vec<u32> = ..` を優先する。
- 早期 return やアンワインドでも実行されなければならない後始末には**ドロップガード**を使う。`let _ = ..` は即座にドロップされるので、名前に束縛する（`let _guard = ..`）。
- **所有権が混在してキャプチャするクロージャ:** ブロック内で再束縛してから `move` する:

  ```rust
  let job = {
      let cfg = cfg.clone();
      move || run(cfg, data)
  };
  ```

- **インポートのスタイル:** モジュールパスごとに 1 つの `use`（`use foo::bar::{Bar, Baz};`）。型とトレイトはインポートして修飾なしで使い（`Regex`）、自由関数はモジュールで修飾する（`mem::take`、`fs::read`）。トレイトは、ファイル全体で使うのでない限り、それを必要とする関数の内側でインポートする。グロブは、テストの `use super::*`、マッチ対象の関数内での `use Enum::*`、`use bevy::prelude::*` のようなフレームワークの prelude を除いて使わない。
- **マジックナンバー**は、値の出所と変更が何に影響するかを書いたドキュメントコメント付きの名前付き `const` にする。
- **ログ:** CLI 自身の標準出力を除き、`println!` / `dbg!` ではなく `tracing` か `log` による構造化イベントを使う。

## 7. 並行性（concurrency）と非同期（async）

- 公開型と、それが返す future は `Send`（通常は `Sync` も）であるべきである。リファクタリングで気づかないうちに退行しないよう、コンパイル時チェックで固定する:

  ```rust
  const _: () = {
      const fn assert_send<T: Send>() {}
      assert_send::<MyClient>();
  };
  ```

  `Rc` や `RefCell` の借用を `.await` をまたいで保持すると、future は `!Send` になる。
- 共有状態よりメッセージパッシング（チャネル）を優先する。共有が必要な場合は、関連する不変条件を持つデータを 1 つのロックの下に置き、ロックのスコープを数行に収め、ロックを保持している間にユーザーのクロージャを呼ばず、公開メソッドから `MutexGuard` を返さない。
- `fn -> impl Future` ではなく `async fn` を書く。ただしトレイト内、またはホットパスで非同期ブロックの外でセットアップを実行する必要がある場合は除く。
- async 内の長い CPU バウンドな処理は、yield する（数十マイクロ秒ごとに `tokio::task::yield_now().await`）か、`spawn_blocking` に移す。
- ライブラリコードは、生のスレッドを spawn したり、ランタイムを前提としたりしない。エグゼキュータ、spawn 関数、または `impl AsyncRead` / `impl Read` を呼び出し側から受け取る。

## 8. unsafe と FFI

- `unsafe` は、次の 3 つの理由のいずれかでのみ書く: 安全なコードでは表現できない新しい抽象化、ベンチマークで裏付けられた性能上の必要、FFI とプラットフォーム呼び出し。まず std と十分にレビューされた crate を使う。それらには監査済みの `unsafe` がすでに含まれている。
- すべての `unsafe` ブロックまたは impl に、不変条件がなぜ成り立つかを述べる `// SAFETY:` コメントを付ける。すべての `unsafe fn` に、呼び出し側が守らなければならないことを列挙する `# Safety` ドキュメントのセクションを付ける。`unsafe_op_in_unsafe_fn` を有効にする。
- `unsafe` は、その不変条件を維持できる最小のモジュールに閉じ込め、安全な API で包む。モジュール境界が健全性（soundness）の境界である。安全な呼び出しのどんな列によっても未定義動作（UB）を引き起こしうる安全な関数は不健全（unsound）であり、不健全なコードは決して許されない。
- 関数を `unsafe` にするのは、誤用が未定義動作を引き起こしうる場合だけで、危険だからではない（`delete_database()` は安全な関数である）。
- enum のキャストやライフタイムの回避に `transmute` を使わず、コンパイラを黙らせるために `unsafe impl Send` を使わない。
- unsafe コードは Miri の下で、敵対的な入力を使ってテストする。
- FFI: 共有する構造体には `#[repr(C)]`、サイズ指定付きの整数型、文字列には `CString` / `CStr`、確保と解放は同じ側で行い、C が所有するポインタは `Drop` で解放する RAII 型で包み、null を検査して `Result` を返し、境界でパニックを `catch_unwind` で止める。バインディングは `foo-sys` crate で `bindgen` を使って生成し、ビジネスロジックは安全なコア crate に置く。

## 9. crate、モジュール、依存関係

- フラットな `crates/` ワークスペース（workspace）に、**小さく単一目的の crate を優先する**。ある crate を別の crate の `src/` の中に入れ子にしない。crate が 2 つ目の目的やサブディレクトリを持つようになったら分割する。バージョンと lint は `[workspace.dependencies]` と `[workspace.lints]` で共有する。
- **モジュール:** 末端のモジュールは、その主要な項目にちなんで名付ける（`Foo` は `foo.rs` に置く）。非末端のモジュールには `mod` 宣言と再エクスポートだけを置く。本質的な項目は crate のルートに置き、残りは種類（`traits`、`errors`）ではなくユースケース（`account`、`network`）でまとめる。prelude を定義しない。
- **再エクスポートは個別に**行い（`pub use foo::{A, B};`）、グロブでは行わない。
- **依存関係:** `build.rs` とプロシージャルマクロを含め、すべてがコンパイル時間、バイナリサイズ、サプライチェーンへの露出というコストを持つ。範囲指定（`"1"`、`"1.4"`）を使い、`"*"` や不要な `"="` は使わない。バイナリでは `Cargo.lock` をコミットする。`cargo tree --duplicates`、`cargo deny`、`cargo udeps`、`cargo audit` で監査する。
- **feature は加算的で、素の名前にする:** `std`、`serde`、`alloc`、`test-util`。`no-std`、`use-serde`、公開項目を取り除いたり変えたりする feature は使わない。構造体のフィールドやトレイトメソッドを feature で切り替えない。モックとフェイクは `test-util` の背後に置く。
- **セマンティックバージョニング:** 破壊的変更には、公開項目の削除や名前変更、`#[non_exhaustive]` でない enum へのバリアントの追加、公開で構築可能な構造体へのフィールドの追加、トレイト境界の追加、トレイトを非オブジェクト安全にすることが含まれる。削除する前に、マイナーリリースで非推奨にし、メジャーリリースで削除する。新しい crate には最新の stable エディションを使い、MSRV は意図して設定する。
- `main()` の前にコードを実行しない（`ctor` 風の crate を使わない）。stable ツールチェーンで unstable 機能を使わない。

## 10. ドキュメントとコメント

- すべての公開項目に `///`、すべての公開モジュールと crate ルートの先頭に `//!` を付ける。最初の文は約 15 語の 1 行にする。一覧表示で要約になるからである。
- セクションは、該当するものを次の順に置く: `# Examples`、`# Errors`、`# Panics`、`# Safety`。例では、ユーザーがそのままコピーするので、`unwrap()` ではなく `?` を使い、`fn main` は `# ` 行で隠す。パラメータは表ではなく文章で説明する。
- シグネチャが語れないことを文書化する: 事前条件、副作用、所有権の移転、計算量、そして理由。型や名前を言い換えない。`remove_element` に `/// Removes an element.` を付けるのはノイズである。
- 項目へのリンクは `` [`Type`] `` で張る。ユーザーが決して起動しない impl（`From<PrivateError> for PublicError`）は `#[doc(hidden)]` で隠す。
- `//` コメントは何をではなく、なぜを説明する: `// SAFETY:`、`// TODO(issue-123):`、自明でないマジックナンバー、リンク付きの回避策。設計日誌、「なぜ X を選んだか」のエッセイ、ルール準拠の表をコードのドキュメントに書かない。最終状態を文書化する。

## 11. テスト

- ユニットテストは、プライベートな内部のために `#[cfg(test)] mod tests { use super::*; .. }` に置く。公開 API から到達できるものは `tests/` の統合テストに置き、どちらでもよい場合はそちらを優先する。ドキュメントの例もテストである。
- 言い換えた定数や鏡写しの分岐ではなく、観測可能な振る舞いと性質（単調性、往復変換、冪等性）をテストする。
- バグを直す前に、失敗するテストを書く。feature の組み合わせとプラットフォーム固有の経路をそれぞれカバーする。
- I/O、時間、乱数、ネットワークを行うものはすべてモックできなければならない: I/O を行う `Default` ではなく、`test-util` の背後の `new_mocked() -> (Self, MockCtrl)`。
- 信頼できない入力のパーサーは `cargo fuzz` でファズする。ベンチマークは `criterion` か `divan` と `std::hint::black_box` で行う。`unsafe` には Miri を走らせる。
- 失敗が読みやすくなるよう、アサーションに文脈を付ける: `assert_eq!(got, want, "input {input:?}")`。

## 12. 性能（順序どおりに）

まず使いやすさを設計し、計測してから最適化する。最適化する場合は次のようにする。push ループより `Vec::with_capacity` か `collect()`。ホットな API では、呼び出し側が所有するバッファを再利用する（`fn read_into(&mut self, buf: &mut Vec<u8>)`）。長寿命の不変シーケンスには `Box<[T]>`、`Box<str>`、`Arc<str>`。容量予約なしで構築した長寿命のコレクションには `shrink_to_fit`。信頼できるキーに限って、より高速なハッシャ（`foldhash`、`FxHash`）。要素ごとのロックではなくバッチ処理。アプリケーションは `mimalloc` のような `#[global_allocator]` を設定してよい。`Copy` は小さな単純型に derive し、大きな型には決して derive しない。

## 13. 最終チェックリスト

Rust コードを返す前に、次を確認する。

- `cargo fmt`、`cargo clippy -- -D warnings`、`cargo test` がクリーンである。
- テスト以外に `unwrap()` がない（`main` では `Result` を返して `?` を使うか、`expect` を使う）。すべての `expect`、`assert`、`panic` に、関連する値を含むメッセージがある。
- 公開関数は、`&String` や `&Vec<T>` ではなく、`&str`、`&[T]`、`impl AsRef<_>`、`impl IntoIterator` を取る。
- すべての公開型が `Debug` と該当する一般的なトレイトを derive している。エラー型が `Error + Display + Send + Sync + 'static` を実装している。
- 公開シグネチャに `bool` パラメータがない。対応する `PartialEq` と `Hash` を伴わない手書きの `Ord` がない。
- 借用チェッカーを満足させるだけの `.clone()` がない。
- グロブ（フレームワークの prelude を除く）も、自前の prelude も、漏れたサードパーティの型もない。
- すべての `unsafe` ブロックに `// SAFETY:` コメントがあり、すべての `unsafe fn` に `# Safety` ドキュメントがある。
- 公開項目に、1 行の要約と、該当する場合は `# Errors` / `# Panics` を含むドキュメントがある。
- アプリケーションコードは単純なままで、ライブラリコードは API ルールに従っている。

## 参考資料

ルールの背後にある理由や、タスクのための完全なチェックリストが必要なときに読む。それぞれが 1 つの出典を凝縮したダイジェストである。

- `references/rust-api-guidelines.md` (https://rust-lang.github.io/api-guidelines/):
  公開 API や crate の設計。54 のチェックリスト項目すべてと規約。
- `references/effective-rust.md` (https://www.lurklurk.org/effective-rust/): 選択肢の
  比較: ジェネリクスと `dyn`、`Result` とパニック、イテレータとループ、借用チェッカー対策、依存関係、CI。
- `references/rust-design-patterns.md` (https://rust-unofficial.github.io/patterns/):
  コード付きのイディオム、パターン、アンチパターン。
- `references/microsoft-rust-guidelines.md` (https://microsoft.github.io/rust-guidelines/):
  エラー構造体の設計、パニック方針、unsafe 方針、非同期、ワークスペースのレイアウト、性能。
- `references/google-rust-style-guide.md` (https://google.github.io/styleguide/rustguide.html):
  フォーマット、インポート、モジュールのレイアウト、アクセサの命名、アプリケーションとライブラリ。
- `references/bevy.md` (https://docs.rs/bevy/0.20.0): crate が Bevy を使う場合は最初にこれを読む。

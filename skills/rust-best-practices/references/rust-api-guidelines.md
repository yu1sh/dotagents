# Rust API Guidelines（要約）

出典: https://rust-lang.github.io/api-guidelines/ （rust-lang 公式プロジェクト）。公開 API の
設計やレビュー、crate の公開のときに読む。チェックリスト全 54 項目を、原典と同じ分類で
網羅している。

## 命名

- **C-CASE**: 型、トレイト、enum バリアントは `UpperCamelCase`。モジュール、関数、メソッド、
  ローカル変数は `snake_case`。定数と static は `SCREAMING_SNAKE_CASE`。型パラメータは短く
  （`T`）、ライフタイムは短い小文字（`'a`、`'de`）。頭字語は `UpperCamelCase` では 1 語として
  扱い（`Uuid`、`Stdin`）、`snake_case` では小文字にする（`is_xid_start`）。crate 名に `-rs` や
  `-rust` の接辞を付けない。
- **C-CONV**: 場当たり的な変換の接頭辞:

  | 接頭辞 | コスト | 所有権 |
  |---|---|---|
  | `as_` | 無償 | 借用 -> 借用 |
  | `to_` | 高い | 借用 -> 借用、借用 -> 所有（非 Copy）、所有 -> 所有（Copy） |
  | `into_` | 状況による | 所有 -> 所有（非 Copy） |

  `as_` と `into_` は内部表現を露出する。`to_` は同じ抽象度にとどまるが、処理を行う
  （`Path::to_str` は UTF-8 を検査する）。ラッパーは `into_inner()` で値を取り出す。`mut` は
  型の順序に置く: `as_mut_slice`。
- **C-GETTER**: `get_` 接頭辞を付けない: `first(&self) -> &First`、`first_mut(&mut self)`。
  素の `get` は、取得する対象が明らかに 1 つだけの場合に限る（`Cell::get`）。検査付きの
  アクセサには `unsafe fn get_unchecked` の兄弟を用意する。
- **C-ITER**: コレクションは `iter(&self) -> Iter`（要素は `&U`）、`iter_mut`、
  `into_iter(self) -> IntoIter` を提供する。均質でない型（`str`）は `bytes()`、`chars()` を使う。
- **C-ITER-TY**: イテレータ型はメソッド名にちなんで命名する。`into_iter` -> `IntoIter`、
  `keys` -> `Keys`、`percent_encode` -> `PercentEncode`。
- **C-FEATURE**: feature 名にプレースホルダー的な語を入れない。`use-abc` ではなく `abc`。
  std は `default = ["std"]`、`std = []`、`#![no_std]`、
  `#[cfg(feature = "std")] extern crate std;` で制御する。feature は加算的なので、`no-abc` は
  ほぼ間違いである。
- **C-WORD-ORDER**: 標準ライブラリと一貫させる。エラー型は動詞-目的語-エラーの順
  （`ParseBoolError` にならって `AddrParseError` ではなく `ParseAddrError`）。

## 相互運用性

- **C-COMMON-TRAITS**: 該当する場合は `Copy`、`Clone`、`Eq`、`PartialEq`、`Ord`、`PartialOrd`、
  `Hash`、`Debug`、`Display`、`Default` を積極的に実装する。孤児ルールにより、下流の crate は
  これらを追加できない。`Default` と並べて空の `new()` を用意し、両者の振る舞いを同一にする。
- **C-CONV-TRAITS**: `From`、`TryFrom`、`AsRef`、`AsMut` を実装する。`Into` や `TryInto` は
  直接実装しない。可逆な変換には `From<u16> for u32`、失敗しうる変換には
  `TryFrom<u32> for u16` を使い、`From<u32> for u16` は決して実装しない。
- **C-COLLECT**: コレクションは `FromIterator<T>` と `Extend<T>` を実装し、`collect`、
  `partition`、`unzip` が使えるようにする。
- **C-SERDE**: データ構造の型は、`serde` という名前の任意の feature の背後で
  `Serialize` / `Deserialize` を実装する:
  `#[cfg_attr(feature = "serde", derive(Serialize, Deserialize))]`。
- **C-SEND-SYNC**: `Send` と `Sync` は自動で付く。生ポインタを持つ型では確認し、テストで固定する:
  `fn assert_send<T: Send>() {}` に続けて `assert_send::<MyType>();`。
- **C-GOOD-ERR**: 公開された `Result<T, E>` の `E` は `std::error::Error` を実装し、`Send + Sync`
  であるべき。ボックス化したエラーは `Box<dyn Error + Send + Sync + 'static>`（`'static` により
  `downcast_ref` が使える）。エラー型に `()` を使わない。`Display` のメッセージは小文字で簡潔に、
  末尾に句読点を付けない。非推奨の `description()` は実装しない。
- **C-NUM-FMT**: `|` や `&` で組み合わせる数値風の型（ビットフラグ）は、`LowerHex`、`UpperHex`、
  `Octal`、`Binary` を実装する。量を表す型（`Nanoseconds(u64)`）は不要。
- **C-RW-VALUE**: ジェネリック関数は `R: Read` と `W: Write` を値で受け取る。`&mut R` も `Read`
  を実装するので、呼び出し側は `&mut f` を渡せば引き続き使える。このことをドキュメントに書く。

## マクロ

- **C-EVOCATIVE**: マクロの入力は出力に似せる（`struct S: u32 { .. }`、const 風の項目は `;`
  で終える）。
- **C-MACRO-ATTR**: 項目を出力するマクロは、各項目への属性を受け付け、`#[cfg(..)]` や
  `#[derive(..)]` が使えるようにする。
- **C-ANYWHERE**: 項目マクロは、モジュールスコープでも関数スコープでも動作するようにし、両方を
  テストする。`super::U` を出力すると関数の中では壊れる。
- **C-MACRO-VIS**: 出力される項目は、入力が `pub` を指定しない限り非公開にする。
- **C-MACRO-TY**: `$t:ty` フラグメントは、プリミティブ、相対パス・絶対パス、`super::`、
  ジェネリクスを受け付ける。ローカルの型が見えない入れ子の `pub mod` を出力しない。

## ドキュメント

- **C-CRATE-DOC**: crate レベルのドキュメントは詳細で、例を含める。
- **C-EXAMPLE**: すべての公開モジュール、トレイト、構造体、enum、関数、メソッド、マクロ、型
  エイリアスに、常識の範囲で例を付ける。機械的な使い方ではなく、なぜ使うのかを示す。
- **C-QUESTION-MARK**: 例では `?` を使い、`try!` や `unwrap()` は使わない。利用者がそのまま
  コピーするからだ。足場は `#` 行で隠す:

  ```rust
  /// ```
  /// # use std::error::Error;
  /// # fn main() -> Result<(), Box<dyn Error>> {
  /// let value = parse_it("...")?;
  /// # Ok(())
  /// # }
  /// ```
  ```

- **C-FAILURE**: `Err` を返しうるときは `# Errors`（実装が失敗しうるトレイトメソッドも含む）、
  関数がパニックしうるときは `# Panics`、すべての `unsafe fn` には呼び出し側が守るべき不変条件を
  すべて列挙した `# Safety` を付ける。
- **C-LINK**: 文章中の項目は `` [`Type`] `` でリンクする。
- **C-METADATA**: `[package]` には `authors`、`description`、`license`、`repository`、
  `keywords`、`categories` を入れる。`documentation` は docs.rs にない場合だけ、`homepage` は
  `repository` と異なる場合だけ入れる。
- **C-RELNOTES**: リリースノートを保ち、破壊的変更を明示し、リリースには注釈付きタグ
  （`git tag -a`）を付ける。
- **C-HIDDEN**: 利用者が直接使わない実装には `#[doc(hidden)]` を付ける
  （`From<PrivateError> for PublicError` は `?` を可能にするためだけに存在する）。内部の項目には
  `pub(crate)` を使う。

## 予測可能性

- **C-SMART-PTR**: スマートポインタは固有メソッドを追加しない。関連関数を使う
  （`b.into_raw()` ではなく `Box::into_raw(b)`）。そうすれば呼び出しが指す先の型と曖昧にならない。
- **C-CONV-SPECIFIC**: 変換はより具体的な型に置く（`str::as_bytes`、`str::from_utf8`）。
  `from_` より `to_` / `as_` / `into_` を優先する。そのほうが連鎖させやすい。
- **C-METHOD**: 関数に明確なレシーバがあるなら、メソッドにする
  （`impl Foo { fn frob(&self, w: Widget) }`）。メソッドはインポートが不要で、自動借用され、
  `self` で所有権を表現できる。
- **C-NO-OUT**: 複数の値は、`&mut` の出力引数ではなく、タプルか構造体で返す。例外は、呼び出し側が
  所有するバッファの再利用（`Read::read`）。
- **C-OVERLOAD**: `std::ops` のトレイトは、演算が演算子に似ていて、その性質を共有する場合だけ
  実装する（`Mul` は結合的であるべき）。
- **C-DEREF**: `Deref` / `DerefMut` を実装するのはスマートポインタだけ。型強制とメソッド解決の
  規則は、スマートポインタ向けに設計されている（`Box`、`String`、`Rc`、`Arc`、`Cow`）。
- **C-CTOR**: コンストラクタは静的な固有メソッドにする。主たるものは `new()`、副次的なものは
  `_with_foo` 接尾辞（`open_with_offset`）、I/O リソースはドメインの名前（`File::open`、
  `TcpStream::connect`）、変換コンストラクタは `from_foo` で、`From` と違い `unsafe` にでき
  （`Box::from_raw`）、追加の引数も取れる（`u64::from_str_radix`）。オプションが多いならビルダー
  を使う。

## 柔軟性

- **C-INTERMEDIATE**: すでに行った作業の結果を公開する。`binary_search` は見つからなかった場合に
  挿入位置を返す。`String::from_utf8` のエラーは、有効な接頭辞の長さとバイト列を返す。
  `HashMap::insert` は古い値を返す。
- **C-CALLER-CONTROL**: 関数が所有権を必要とするなら、値で受け取り、借用を内部でクローンしない。
  読むか変更するだけなら `&` / `&mut` で受け取る。`Copy` の境界を付けるのは必要なときだけで、
  安価であることを示すために付けない。
- **C-GENERIC**: 仮定は最小限にする。反復するだけなら、`&[i64]` ではなく
  `fn foo<I: IntoIterator<Item = i64>>(iter: I)`。`File::open` は `AsRef<Path>` を受け取る。
  コストは、コードサイズ、引数ごとに具体型が 1 つ必要になること、シグネチャが冗長になること。
- **C-OBJECT**: トレイトを境界として使うのかオブジェクトとして使うのかを早めに決める。
  ジェネリックメソッドとレシーバ以外の `Self` はオブジェクト安全性を損なう。`where Self: Sized`
  で除外する:

  ```rust
  trait MyTrait {
      fn object_safe(&self, i: i32);
      fn not_object_safe<T>(&self, t: T) where Self: Sized;
  }
  ```

## 型安全性

- **C-NEWTYPE**: `struct Miles(pub f64)` と `struct Kilometers(pub f64)` により、実行時コストゼロで
  静的な区別ができる。（ガイドは Mars Climate Orbiter を例に挙げている。）
- **C-CUSTOM-TYPE**: 意味が曖昧になる場所で `bool`、`u8`、`Option` を渡さない。
  `Widget::new(true, false)` ではなく `Widget::new(Small, Round)`。enum は後から拡張もできる。
- **C-BITFLAG**: 独立したフラグには `bitflags` crate を使う。enum はちょうど 1 つの選択を表す。
  シリアライズや C との相互運用には、明示的な判別値が向く。
- **C-BUILDER**: 型に入力が多い、複合データがある、任意の設定がある、複数の種類がある、構築時に
  副作用がある、といった場合に `TBuilder` を導入する。コンストラクタは必須のデータだけを取り、
  設定メソッドは連鎖し、終端メソッドが構築する。非消費型のビルダー
  （`&mut self -> &mut Self`、終端は `&self`）を優先する: `Command::new("cat").arg("f").spawn()`。
  消費型のビルダーは、終端メソッドが値をムーブして取り出す必要がある場合だけ使う。

## 信頼性

- **C-VALIDATE**: 有効性は、次の優先順位で強制する。静的に（不正な入力を排除する型。
  `fn foo(a: u8)` より `fn foo(a: Ascii)`）、動的に（処理中に検査する。高コストな検査には
  `debug_assert!`）、オプトアウト（確信のある呼び出し側向けの `_unchecked` の兄弟か `raw`
  モジュール）。
- **C-DTOR-FAIL**: デストラクタは決して失敗させない。アンワインド中に失敗するとアボートする。
  `close(self) -> Result<..>` を用意し、`Drop` はベストエフォートにする。
- **C-DTOR-BLOCK**: デストラクタはブロックしない。失敗せずブロックもしない後始末を準備する
  別のメソッドを提供する。

## デバッグ容易性

- **C-DEBUG**: すべての公開型は `Debug` を実装する。例外はまれ。
- **C-DEBUG-NONEMPTY**: 空の値でも、空でない `Debug` 出力を返す
  （`""` -> `"\"\""`、空の vec -> `"[]"`）。

## 将来への備え

- **C-SEALED**: sealed トレイトのパターンを使えば、利用者を壊さずにメソッドを追加できる:

  ```rust
  pub trait TheTrait: private::Sealed { /* ... */ }
  impl TheTrait for usize { /* ... */ }
  mod private {
      pub trait Sealed {}
      impl Sealed for usize {}
  }
  ```

  トレイトが sealed であることを文書化する。
- **C-STRUCT-PRIVATE**: フィールドはデフォルトで非公開にする。公開フィールドは内部表現を固定し、
  不変条件を守れなくする。公開フィールドは、受動的な C 風のデータにだけ使う。
- **C-NEWTYPE-HIDE**: 実装の型は newtype の後ろに隠し（`pub struct MyIter<I>(Enumerate<Skip<I>>)`）、
  内部の型を変更できるようにする。`impl Trait` のほうが簡潔だが、`Debug` / `Clone` の境界では
  扱いにくい。内部 API なら問題ない。
- **C-STRUCT-BOUNDS**: 構造体の定義に、derive できる境界を付けない。
  `struct Bad<T: Clone + Debug + PartialEq>` ではなく
  `#[derive(Clone, Debug, PartialEq)] struct Good<T>`。データ構造に `Clone`、`PartialEq`、
  `PartialOrd`、`Debug`、`Display`、`Default`、`Error`、`Serialize`、`Deserialize` の境界を決して
  付けない。例外は、関連型の参照、`?Sized`、その境界を必要とする `Drop` 実装。

## 必須事項

- **C-STABLE**: 1.0 以降の crate は、公開依存（型が API に現れる crate すべて）も安定している
  必要がある。`From<other_crate::Error>` は `other_crate` を漏らす。
- **C-PERMISSIVE**: Rust 本体に合わせ、`license = "MIT OR Apache-2.0"` とし、両方のライセンス
  ファイルを置く。寛容なライセンスの crate にだけ依存する。

# Bevy（ダイジェスト）

出典: Bevy 0.20 の API ドキュメント（https://docs.rs/bevy/0.20.0 と
https://docs.rs/bevy_ecs/0.20.0 ）、公開されている `Cargo.toml` にある Bevy 自身の lint 設定、
および移行ガイド https://bevy.org/learn/migration-guides/.
bevy 0.20.0（2026 年 10 月）に対して確認済みで、以下の振る舞いはすべてそのバージョンでテストして確かめた。
`Cargo.toml` が `bevy` または `bevy_ecs` に依存しているときに読む。

まずプロジェクトの Bevy のバージョンを確認する。Bevy はリリースごとに API を壊す（0.17 ではイベントが
メッセージに改名され、0.20 ではオブザーバーのジェネリクスが変わった）ので、食い違う場合はこのファイルではなく
`Cargo.lock` のバージョンに従う。

Bevy はシステムを呼び出してその引数を組み立てるので、一般的なルールのいくつかはシステム関数に合わない。
以下の例外は、Bevy のコードに限ってそれらのルールを置き換える。スキルのそれ以外
（エラー、パニック、命名、テスト、unsafe）は引き続き適用される。

## Bevy の規約を守る

**システムパラメータは値で受け取る。** `Res<T>`、`ResMut<T>`、`Query<D, F>`、
`Single<D, F>`、`Commands`、`Local<T>`、`MessageReader<M>`、`MessageWriter<M>` は、
Bevy が 1 回の実行のためにシステムへ渡す借用そのものである。`&Res<T>` に変えたり、
不要な値渡しとして指摘したりしない。通常の借用の助言は、システム内部と、システムが呼び出す
ヘルパー関数では引き続き有効である: `Query` 全体ではなく `&Health` を渡す。

**`use bevy::prelude::*` を使う。** prelude は Bevy が文書化しているインポートのパターンであり、
clippy の `wildcard_imports` は `prelude` を含むパスをすでに除外している。グロブインポートを
禁じるルールは自分のモジュールには引き続き適用されるので、アプリケーションの prelude を
作らない。

**単純なデータのコンポーネントとリソースは公開フィールドを持ってよい。** `Health(pub u32)` や
`Velocity(pub Vec2)` は多くのシステムが読み書きする受動的なデータであり、SKILL.md のセクション 4 にある
受動的データの例外に当たる。フィールドをプライベートにするのは、複数のフィールドが一緒に不変条件を
保つ必要がある場合（ソート済みを保つ必要があるリストなど）だけにする。回復速度と上限のような設定は
単純なデータである: 上限は、ゲッターやパニックするコンストラクタではなく、それを適用するシステムで
強制する。

**複雑なクエリと多数のパラメータは普通である。** Bevy 自身のワークスペースは
`clippy::type_complexity` と `clippy::too_many_arguments` を許可している。crate レベルで許可するか、
複数のシステムで再利用されるクエリには `type` エイリアスを付ける。lint を黙らせるためだけに
システムを分割したり、クエリを独自の `SystemParam` で包んだりしない。パラメータの集まりが
再利用され、名前を付ける価値があるときに `SystemParam` を derive する。

**Lint。** `lints/lints.toml` の BeautifulRust の lint は、`rust_2018_idioms` と clippy の pedantic グループを
有効にし、イディオマティックなシステムシグネチャをすべて指摘してしまう。Bevy の crate では、既存の
`[lints.rust]` と `[lints.clippy]` のテーブルに次の行を追加する。

```toml
# [lints.rust] の下
elided_lifetimes_in_paths = "allow"   # Res<'_, Time> ではなく Res<Time> と書く

# [lints.clippy] の下
needless_pass_by_value = "allow"      # システムパラメータは値で渡される
type_complexity = "allow"             # クエリ型。Bevy 自身のワークスペースも許可している
too_many_arguments = "allow"          # システムは多くのパラメータを取る。Bevy も同じ
```

## 正しさのチェック

これらは、きれいにコンパイルできてしまう Bevy のバグである。書くとき、またはレビューするときに、
すべてのシステムについて確認する。

**競合するクエリはパニックする。** 1 つのシステムの 2 つのパラメータが同じコンポーネントに
可変でアクセスしうる場合、コンパイルは通るが、システムは最初に実行されたときにエラー B0001 で
パニックする。`Query<&mut Health, With<Player>>` と `Query<&mut Health, With<Enemy>>` は、
1 つのエンティティが両方のマーカーを持ちうるので競合する。同じ型の `Res<T>` と `ResMut<T>` を
並べても同様にパニックする（B0002）。クエリは `Without` で互いに素にするか、本当に重なっていて
1 つずつ使う場合は `ParamSet` に入れる。コンパイルが通るものではなく、ゲームのルールに合う
フィルタを選ぶ。

```rust
fn apply_hits(
    mut players: Query<&mut Health, (With<Player>, Without<Enemy>)>,
    mut enemies: Query<&mut Health, (With<Enemy>, Without<Player>)>,
) {
    // 各クエリは別々のエンティティ集合を対象にする。
}
```

**`Commands` は遅延される。** `spawn`、`insert`、`despawn` はキューに積まれ、次の同期ポイント
（`ApplyDeferred`）で反映される。明示的な順序（`.chain()`、`.before()`、`.after()`）を持つ 2 つの
システムの間では、先のシステムが `Commands` を持っていれば、Bevy が自動的に 1 つ挿入する。順序がないと、
キューされた変更が反映される前に別のシステムが実行され、古いワールドを見ることがある。別のシステムの
spawn や despawn を見る必要があるシステムには、明示的な順序が必要である。

**互いに依存するシステムに順序を付ける。** `.chain()` なしで 1 つのタプルに追加されたシステムには
順序がなく、Bevy はフレームごとにどちらの順でも実行しうる。あるシステムが、同じフレームで別の
システムが書くもの（リソース、メッセージ、コンポーネント、spawn）を読むなら、順序を与える:
パイプラインには `.chain()`、1 本の辺には `.after()`、より大きなグループにはシステムセットを使う。

```rust
// check_wave_cleared は、spawn_wave の spawn がキューに積まれたが
// まだ反映されていない状態で実行されてはならない。さもないと敵が 0 体に見え、
// 2 つ目のウェーブが始まってしまう。
app.add_systems(Update, (check_wave_cleared, spawn_wave).chain());
```

**クエリを unwrap しない。** `Query::single()` と `get(entity)` は `Result` を返し、`.unwrap()` は
プレイヤーが死んだときや 2 台目のカメラが現れたときにゲームをクラッシュさせる。ちょうど 1 つの
エンティティがマッチしない限りシステムをスキップする `Single<D, F>` か、
`let Ok(..) = .. else { return };` を使う。システムが `Result` を返して `?` を使うこともできるが、
Bevy のデフォルトのエラーハンドラはエラーでパニックする。静かなものがよければ差し替える:
`app.insert_resource(FallbackErrorHandler(warn))`。

```rust
fn contact_damage(player: Single<(Entity, &Position), With<Player>>) {
    let (player, position) = *player;
    // プレイヤーがちょうど 1 体存在する間だけ実行される。
}
```

**すでに存在しないかもしれないエンティティへのコマンド。** 同じフレームの前の方で despawn された
エンティティへのコマンドは、反映時にエラーとなり、デフォルトのハンドラはパニックする。二重の
despawn（1 フレームで 2 つのヒットが同じ敵を倒す）を防ぐか、エンティティがすでに消えている可能性が
あるなら `try_insert` と `try_despawn` を使う。

**メッセージは読み手ごとに 1 回だけ読まれる。** 各 `MessageReader` は、メッセージを 1 回だけ見る。
フレーム内で書き手より先に実行される読み手は、そのメッセージを次のフレームで見る。同じフレームで
反応する必要があるときは、読み手を書き手の後に順序付ける。

## システムのテスト

`DefaultPlugins` なしのヘッドレスな `App` でシステムを動かす。システムが必要とするリソースを挿入し、
テストが決定的になるよう `Time` を手動で進める。

```rust
#[test]
fn units_move_by_velocity() {
    let mut app = App::new();
    app.init_resource::<Time>().add_systems(Update, move_units);
    let unit = app.world_mut().spawn((Position(Vec2::ZERO), Velocity(Vec2::X * 10.0))).id();
    app.world_mut().resource_mut::<Time>().advance_by(Duration::from_secs(2));

    app.update();

    assert_eq!(app.world().get::<Position>(unit), Some(&Position(Vec2::X * 20.0)));
}
```

プラグイン全体を追加して `app.update()` を 2 回呼ぶスモークテストも 1 つ追加する。競合するクエリや
欠けているリソースは、システムが最初に実行されたときにしか現れないので、システムを 1 つずつ追加する
テストがすべて通っても、プラグインが最初のフレームでパニックすることがある。

# ライフタイムのパターン

## 基本的なライフタイム注釈

### 必要になるとき
```rust
// ERROR: ライフタイム指定子がない
fn longest(x: &str, y: &str) -> &str {
    if x.len() > y.len() { x } else { y }
}

// FIX: 明示的なライフタイム
fn longest<'a>(x: &'a str, y: &'a str) -> &'a str {
    if x.len() > y.len() { x } else { y }
}
```

### ライフタイム省略規則
1. 入力の各参照は、それぞれ独自のライフタイムを持つ
2. 入力ライフタイムが 1 つなら、出力も同じものを使う
3. `&self` または `&mut self` があれば、出力は self のライフタイムを使う

```rust
// 次の 2 つは同等（省略が適用される）:
fn first_word(s: &str) -> &str { ... }
fn first_word<'a>(s: &'a str) -> &'a str { ... }

// self を持つメソッド（省略が適用される）:
impl MyStruct {
    fn get_ref(&self) -> &str { ... }
    // 次と同等:
    fn get_ref<'a>(&'a self) -> &'a str { ... }
}
```

---

## 構造体のライフタイム

### 参照を保持する構造体
```rust
// 参照を持つ構造体はライフタイムを宣言しなければならない
struct Excerpt<'a> {
    part: &'a str,
}

impl<'a> Excerpt<'a> {
    fn level(&self) -> i32 { 3 }

    // self のライフタイムに結び付いた参照を返す
    fn get_part(&self) -> &str {
        self.part
    }
}
```

### 構造体に複数のライフタイムを持たせる
```rust
struct Multi<'a, 'b> {
    x: &'a str,
    y: &'b str,
}

// 参照のライフタイムが異なりうる場合に使う
fn make_multi<'a, 'b>(x: &'a str, y: &'b str) -> Multi<'a, 'b> {
    Multi { x, y }
}
```

---

## 'static ライフタイム

### 使うとき
```rust
// 文字列リテラルは 'static
let s: &'static str = "hello";

// 所有されたデータは 'static になるようリークさせられる
let leaked: &'static str = Box::leak(String::from("hello").into_boxed_str());

// スレッドの spawn には 'static か move が必要
std::thread::spawn(move || {
    // クロージャがデータを所有するので 'static を満たす
});
```

### 'static を使いすぎない
```rust
// BAD: 不必要に 'static を要求している
fn process(s: &'static str) { ... }

// GOOD: ジェネリックなライフタイムを使う
fn process<'a>(s: &'a str) { ... }
// または
fn process(s: &str) { ... }  // ライフタイム省略
```

---

## 高階トレイト境界（HRTB）

### for<'a> 構文
```rust
// 任意のライフタイムで動く関数
fn apply_to_ref<F>(f: F)
where
    F: for<'a> Fn(&'a str) -> &'a str,
{
    let s = String::from("hello");
    let result = f(&s);
    println!("{}", result);
}
```

### よくある用途: クロージャの境界
```rust
// 任意のライフタイムを借用するクロージャ
fn filter_refs<F>(items: &[&str], pred: F) -> Vec<&str>
where
    F: for<'a> Fn(&'a str) -> bool,
{
    items.iter().copied().filter(|s| pred(s)).collect()
}
```

---

## ライフタイム境界

### 'a: 'b（アウトライブ）
```rust
// 'a は少なくとも 'b と同じ長さ生きなければならない
fn coerce<'a, 'b>(x: &'a str) -> &'b str
where
    'a: 'b,
{
    x
}
```

### T: 'a（型がライフタイムより長く生きる）
```rust
// T は少なくとも 'a と同じ長さ生きなければならない
struct Wrapper<'a, T: 'a> {
    value: &'a T,
}

// トレイトオブジェクトでよく使うパターン
fn use_trait<'a, T: MyTrait + 'a>(t: &'a T) { ... }
```

---

## よくあるライフタイムの間違い

### 間違い 1: ローカル変数への参照を返す
```rust
// WRONG
fn dangle() -> &String {
    let s = String::from("hello");
    &s  // s はドロップされ、参照は無効になる
}

// RIGHT
fn no_dangle() -> String {
    String::from("hello")
}
```

### 間違い 2: ライフタイムの衝突
```rust
// WRONG: ライフタイムが短い y への参照を返す可能性がある
fn wrong<'a, 'b>(x: &'a str, y: &'b str) -> &'a str {
    y  // ERROR: 'b は 'a ほど長く生きるとは限らない
}

// RIGHT: 同じライフタイムを使うか、境界を追加する
fn right<'a>(x: &'a str, y: &'a str) -> &'a str {
    y  // OK: どちらも 'a のライフタイムを持つ
}
```

### 間違い 3: 構造体が参照より長く生きる
```rust
// WRONG: s は、参照先の文字列より長く生きる可能性がある
let r;
{
    let s = String::from("hello");
    r = Excerpt { part: &s };  // ERROR
}
println!("{}", r.part);  // s はすでにドロップされている

// RIGHT: 参照元が構造体より長く生きるようにする
let s = String::from("hello");
let r = Excerpt { part: &s };
println!("{}", r.part);  // OK: s はまだスコープ内にある
```

---

## サブタイピングと変性

### 共変性
```rust
// &'a T は 'a について共変
// &'short が期待される場所で &'long を使える
fn example<'short, 'long: 'short>(long_ref: &'long str) {
    let short_ref: &'short str = long_ref;  // OK: 共変性
}
```

### 不変性（invariance）
```rust
// &'a mut T は 'a について不変（invariant）
fn example<'a, 'b>(x: &'a mut &'b str, y: &'b str) {
    *x = y;  // 'a と 'b が異なる場合は ERROR
}
```

### 実用上の影響
```rust
// 共変性のおかげで、これは動く
fn accept_any<'a>(s: &'a str) { ... }

let s = String::from("hello");
let long_lived: &str = &s;
accept_any(long_lived);  // 'long は 'short に型強制される
```

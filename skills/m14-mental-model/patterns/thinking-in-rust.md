# Rust 流の考え方: メンタルモデル

## 中核となるメンタルモデル

### 1. リソース管理としての所有権（ownership）

```
従来:  「このデータへのポインタを持っているのは誰か」
Rust:  「このデータを所有し、解放する責任を負うのは誰か」
```

重要な洞察: すべての値には所有者がちょうど 1 つ存在する。所有者がスコープを抜けると、値はドロップされる。

```rust
{
    let s = String::from("hello");  // s が String を所有する
    // s を使う...
}  // s がスコープを抜け、String がドロップされる（メモリが解放される）
```

### 2. 一時的なアクセスとしての借用

```
従来:  「このポインタから読むだけだ」
Rust:  「この値を借りている。責任は引き続き所有者にある」
```

重要な洞察: 借用は図書館の本のようなもの。読めるが、返さなければならない。

```rust
fn print_length(s: &String) {  // s を借用する
    println!("{}", s.len());
}  // 借用は終わり、s は引き続き呼び出し側が所有する

let my_string = String::from("hello");
print_length(&my_string);  // 関数に貸す
println!("{}", my_string);  // まだ手元にある
```

### 3. 有効なスコープとしてのライフタイム

```
従来:  「このポインタがまだ有効であることを祈る」
Rust:  「参照がどれだけの間有効かをコンパイラが正確に追跡する」
```

重要な洞察: 参照は、指しているデータより長く生きられない。

```rust
fn longest<'a>(x: &'a str, y: &'a str) -> &'a str {
    // 'a は、戻り値の参照が両方の入力が有効である間だけ有効であることを意味する
    if x.len() > y.len() { x } else { y }
}
```

---

## 視点の切り替え

### 「すべてが参照」の世界から（Java/C#）

Java のメンタルモデル:
```java
// すべてが暗黙の参照になる
User user = new User("Alice");  // user は参照
List<User> users = new ArrayList<>();
users.add(user);  // 参照を共有する
user.setName("Bob");  // リスト側にも影響する
```

Rust のメンタルモデル:
```rust
// 値は所有され、共有は明示的に行う
let user = User::new("Alice");  // user は所有されている
let mut users = vec![];
users.push(user);  // user は vec にムーブされ、もう使えない
// user.set_name("Bob");  // エラー: user はムーブ済み

// 共有が必要な場合:
use std::rc::Rc;
let user = Rc::new(User::new("Alice"));
let user2 = Rc::clone(&user);  // 明示的な共有所有権
```

### 「手動のメモリ管理」の世界から（C/C++）

C のメンタルモデル:
```c
char* s = malloc(100);
// ... free(s) を忘れずに呼ばなければならない ...
// ... 早期リターンしたらどうなる? ...
// ... 例外が発生したらどうなる? ...
free(s);
```

Rust のメンタルモデル:
```rust
let s = String::with_capacity(100);
// ... s を使う ...
// free は不要。スコープが終わると Rust が s を自動でドロップする
// 早期リターンやパニックなど、どんな制御フローでも同じ
```

### 「ガベージコレクション」の世界から（Go/Python）

GC のメンタルモデル:
```python
# オブジェクトを作れば、あとは GC がうまくやる
users = []
for name in names:
    users.append(User(name))
# GC はあとで、都合のよいときに動く
```

Rust のメンタルモデル:
```rust
let users: Vec<User> = names
    .iter()
    .map(|name| User::new(name))
    .collect();
// users がスコープを抜けたまさにその時点でメモリが解放される
// 決定的で、GC の停止もなく、メモリ使用量が予測不能になることもない
```

---

## 自問すべき問い

### 関数を設計するとき

1. **この関数はデータを所有する必要があるか。それとも読むだけでよいか。**
   - 保持する必要がある: 所有権を取る（`fn process(data: Vec<T>)`）
   - 読むだけ: 借用する（`fn process(data: &[T])`）
   - 変更する必要がある: 可変借用する（`fn process(data: &mut Vec<T>)`）

2. **戻り値に入力への参照が含まれるか。**
   - 含まれる: ライフタイム注釈が必要
   - 含まれない: たいていはライフタイム省略で済む

### 構造体を設計するとき

1. **この構造体はデータを所有すべきか、参照すべきか。**
   - 長く生き、独立している: 所有する（`name: String`）
   - 短命なビュー: 参照する（`name: &'a str`）

2. **複数の部分が同じデータにアクセスする必要があるか。**
   - シングルスレッド: `Rc<T>` または `Rc<RefCell<T>>`
   - マルチスレッド: `Arc<T>` または `Arc<Mutex<T>>`

### 借用チェッカーのエラーに遭遇したとき

1. **ムーブした後の値を使おうとしていないか。**
   - clone する、借用する、またはコードの構造を組み直す

2. **可変参照を複数持とうとしていないか。**
   - 変更のスコープを分ける、内部可変性を使う、または設計し直す

3. **参照が参照元より長く生きていないか。**
   - 代わりに所有されたデータを返す、または `'static` を使う

---

## よく使うパターン

### clone という逃げ道

借用チェッカーと格闘しているとき、`.clone()` で解決することが多い。

```rust
// これはできない。二重に借用している
let mut map = HashMap::new();
for key in map.keys() {
    map.insert(key.clone(), process(key));  // エラー: map が二重に借用されている
}

// clone で回避する
let keys: Vec<_> = map.keys().cloned().collect();
for key in keys {
    map.insert(key.clone(), process(&key));  // OK
}
```

ただし「もっと良い設計はないか」を問うこと。clone よりも構造の組み直しのほうが良いことが多い。

### 「所有させる」パターン

ライフタイムが複雑になったら、構造体にデータを所有させる。

```rust
// 複雑: 参照を持つ構造体
struct Parser<'a> {
    input: &'a str,
    current: &'a str,
}

// より単純: 構造体がデータを所有する
struct Parser {
    input: String,
    position: usize,
}
```

### 「借用を分割する」パターン

```rust
struct Data {
    field_a: Vec<i32>,
    field_b: Vec<i32>,
}

// self を可変で二重に借用することはできない
fn process(&mut self) {
    // for a in &self.field_a {
    //     self.field_b.push(*a);  // エラー
    // }

    // 借用を分割する
    let Data { field_a, field_b } = self;
    for a in field_a.iter() {
        field_b.push(*a);  // OK: 借用が別々になっている
    }
}
```

---

## Rust のやり方

### 型システムを活用する

```rust
// 避ける: 文字列だらけの型付け
fn connect(host: &str, port: &str) { ... }
connect("8080", "localhost");  // 順序を間違えている

// 推奨: 強い型付け
struct Host(String);
struct Port(u16);
fn connect(host: Host, port: Port) { ... }
// connect(Port(8080), Host("localhost".into()));  // コンパイルエラー
```

### 不正な状態を表現できなくする

```rust
// 避ける: 実行時のチェック
struct Connection {
    socket: Option<Socket>,
    connected: bool,
}

// 推奨: 型で状態を強制する
enum Connection {
    Disconnected,
    Connected { socket: Socket },
}
```

### コンパイラに導いてもらう

```rust
// まず、やりたいことから書き始める
fn process(data: ???) -> ???

// コンパイラのエラーが教えてくれる:
// - どんな型が必要か
// - どんなライフタイムが必要か
// - どんな境界（bound）が必要か

// エラーメッセージはドキュメントである
```

---

## まとめ: Rust のメンタルモデル

1. **値には所有者がいる** - 同時にちょうど 1 つ
2. **借用は貸し出し** - 一時的なアクセスであり、責任は所有者に残る
3. **ライフタイムはスコープ** - コンパイラが有効性を追跡する
4. **型は制約を表現する** - バグを防ぐために使う
5. **コンパイラは味方** - 逆らわず、一緒に進める

行き詰まったら:
- まず clone して先へ進む
- 借用ではなく所有する形に組み直す
- 自問する: 「コンパイラは何を伝えようとしているのか」

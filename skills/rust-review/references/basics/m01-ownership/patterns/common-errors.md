# よくある所有権エラーと修正

## E0382: ムーブ済みの値の使用

### エラーパターン
```rust
let s = String::from("hello");
let s2 = s;          // s はここでムーブされた
println!("{}", s);   // ERROR: ムーブ後に値が借用された
```

### 修正の選択肢

**選択肢 1: クローンする（所有権が不要な場合）**
```rust
let s = String::from("hello");
let s2 = s.clone();  // s をクローンした
println!("{}", s);   // OK: s はまだ有効
```

**選択肢 2: 借用する（変更が不要な場合）**
```rust
let s = String::from("hello");
let s2 = &s;         // ムーブではなく借用
println!("{}", s);   // OK
println!("{}", s2);  // OK
```

**選択肢 3: Rc/Arc を使う（共有所有権の場合）**
```rust
use std::rc::Rc;
let s = Rc::new(String::from("hello"));
let s2 = Rc::clone(&s);  // 共有所有権
println!("{}", s);       // OK
println!("{}", s2);      // OK
```

---

## E0597: 借用された値の寿命が足りない

### エラーパターン
```rust
fn get_str() -> &str {
    let s = String::from("hello");
    &s  // ERROR: s はここでドロップされるのに、参照を返している
}
```

### 修正の選択肢

**選択肢 1: 所有された値を返す**
```rust
fn get_str() -> String {
    String::from("hello")  // 所有された値を返す
}
```

**選択肢 2: 'static ライフタイムを使う**
```rust
fn get_str() -> &'static str {
    "hello"  // 文字列リテラルは 'static ライフタイムを持つ
}
```

**選択肢 3: 参照を引数に受け取る**
```rust
fn get_str<'a>(s: &'a str) -> &'a str {
    s  // 入力と同じライフタイムの参照を返す
}
```

---

## E0499: 可変として 2 回以上借用できない

### エラーパターン
```rust
let mut s = String::from("hello");
let r1 = &mut s;
let r2 = &mut s;  // ERROR: 2 つ目の可変借用
println!("{}, {}", r1, r2);
```

### 修正の選択肢

**選択肢 1: 借用を順番に行う**
```rust
let mut s = String::from("hello");
{
    let r1 = &mut s;
    r1.push_str(" world");
}  // r1 がスコープを抜ける
let r2 = &mut s;  // OK: r1 はもう存在しない
```

**選択肢 2: 内部可変性のため RefCell を使う**
```rust
use std::cell::RefCell;
let s = RefCell::new(String::from("hello"));
let mut r1 = s.borrow_mut();
// 再度借用する前に r1 をドロップする
drop(r1);
let mut r2 = s.borrow_mut();
```

---

## E0502: 不変借用が存在する間は可変として借用できない

### エラーパターン
```rust
let mut v = vec![1, 2, 3];
let first = &v[0];      // 不変借用
v.push(4);              // ERROR: 不変借用が存在する間の可変借用
println!("{}", first);
```

### 修正の選択肢

**選択肢 1: 先に不変借用の使用を終える**
```rust
let mut v = vec![1, 2, 3];
let first = v[0];       // 借用ではなく値をコピー
v.push(4);              // OK
println!("{}", first);  // OK: コピーした値を使っている
```

**選択肢 2: 変更する前にクローンする**
```rust
let mut v = vec![1, 2, 3];
let first = v[0].clone();  // T: Clone の場合
v.push(4);
println!("{}", first);
```

---

## E0507: 借用された内容からムーブできない

### エラーパターン
```rust
fn take_string(s: &String) {
    let moved = *s;  // ERROR: 借用された内容からムーブできない
}
```

### 修正の選択肢

**選択肢 1: クローンする**
```rust
fn take_string(s: &String) {
    let cloned = s.clone();
}
```

**選択肢 2: 関数シグネチャで所有権を取る**
```rust
fn take_string(s: String) {  // 所有権を取る
    let moved = s;
}
```

**選択肢 3: Option/Default 型には mem::take を使う**
```rust
fn take_from_option(opt: &mut Option<String>) -> Option<String> {
    std::mem::take(opt)  // None に置き換え、所有された値を返す
}
```

---

## E0515: ローカル変数への参照を返している

### エラーパターン
```rust
fn create_string() -> &String {
    let s = String::from("hello");
    &s  // ERROR: ローカル変数への参照は返せない
}
```

### 修正の選択肢

**選択肢 1: 所有された値を返す**
```rust
fn create_string() -> String {
    String::from("hello")
}
```

**選択肢 2: static/const を使う**
```rust
fn get_static_str() -> &'static str {
    "hello"
}
```

---

## E0716: 借用中に一時値がドロップされた

### エラーパターン
```rust
let r: &str = &String::from("hello");  // ERROR: 一時値がドロップされた
println!("{}", r);
```

### 修正の選択肢

**選択肢 1: 先に変数へバインドする**
```rust
let s = String::from("hello");
let r: &str = &s;
println!("{}", r);
```

**選択肢 2: 参照を使う let バインディングにする**
```rust
let r: &str = {
    let s = String::from("hello");
    // s.as_str()  // ERROR: まだ一時値のまま
    Box::leak(s.into_boxed_str())  // 極端な手段: 'static のためにリークさせる
};
```

---

## パターン: ループでの所有権の問題

### エラーパターン
```rust
let strings = vec![String::from("a"), String::from("b")];
for s in strings {
    println!("{}", s);
}
// ERROR: strings はループにムーブされた
println!("{:?}", strings);
```

### 修正の選択肢

**選択肢 1: 参照でイテレートする**
```rust
let strings = vec![String::from("a"), String::from("b")];
for s in &strings {
    println!("{}", s);
}
println!("{:?}", strings);  // OK
```

**選択肢 2: iter() を使う**
```rust
for s in strings.iter() {
    println!("{}", s);
}
```

**選択肢 3: 必要ならクローンする**
```rust
for s in strings.clone() {
    // クローンした Vec を消費する
}
println!("{:?}", strings);  // 元の Vec はまだ使える
```

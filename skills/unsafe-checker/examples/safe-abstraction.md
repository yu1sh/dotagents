# 安全な抽象化の例

unsafe コードの上に安全な API を構築する例。

## 例 1: 境界チェック付きの単純なラッパー

```rust
/// 内部では無チェックのアクセスを行い、
/// 外部には安全なアクセスを提供するスライスラッパー。
pub struct SafeSlice<'a, T> {
    ptr: *const T,
    len: usize,
    _marker: std::marker::PhantomData<&'a T>,
}

impl<'a, T> SafeSlice<'a, T> {
    /// 通常のスライスから SafeSlice を作る。
    pub fn new(slice: &'a [T]) -> Self {
        Self {
            ptr: slice.as_ptr(),
            len: slice.len(),
            _marker: std::marker::PhantomData,
        }
    }

    /// 安全な get - Option を返す。
    pub fn get(&self, index: usize) -> Option<&T> {
        if index < self.len {
            // SAFETY: index < len を今確認した
            Some(unsafe { &*self.ptr.add(index) })
        } else {
            None
        }
    }

    /// unsafe な get - 呼び出し側が境界を保証しなければならない。
    ///
    /// # Safety
    /// `index` は `self.len()` 未満でなければならない。
    pub unsafe fn get_unchecked(&self, index: usize) -> &T {
        debug_assert!(index < self.len);
        &*self.ptr.add(index)
    }

    pub fn len(&self) -> usize {
        self.len
    }
}
```

## 例 2: Drop を持つリソースラッパー

```rust
use std::ptr::NonNull;

/// C が確保したバッファの安全なラッパー。
pub struct CBuffer {
    ptr: NonNull<u8>,
    len: usize,
}

extern "C" {
    fn c_alloc(size: usize) -> *mut u8;
    fn c_free(ptr: *mut u8);
}

impl CBuffer {
    /// 新しいバッファを作る。確保に失敗したら None を返す。
    pub fn new(size: usize) -> Option<Self> {
        let ptr = unsafe { c_alloc(size) };
        NonNull::new(ptr).map(|ptr| Self { ptr, len: size })
    }

    /// バッファのスライスビューを返す。
    pub fn as_slice(&self) -> &[u8] {
        // SAFETY: ptr は len バイトにわたって有効（c_alloc の契約による）
        unsafe { std::slice::from_raw_parts(self.ptr.as_ptr(), self.len) }
    }

    /// 可変スライスビューを返す。
    pub fn as_mut_slice(&mut self) -> &mut [u8] {
        // SAFETY: &mut self を持っているので排他アクセスである
        unsafe { std::slice::from_raw_parts_mut(self.ptr.as_ptr(), self.len) }
    }
}

impl Drop for CBuffer {
    fn drop(&mut self) {
        // SAFETY: ptr は c_alloc で確保され、まだ解放されていない
        unsafe { c_free(self.ptr.as_ptr()); }
    }
}

// 二重解放を防ぐ
impl !Clone for CBuffer {}

// スレッド間で送っても安全（c_alloc がスレッド安全だと仮定）
unsafe impl Send for CBuffer {}
```

## 例 3: UnsafeCell による内部可変性

```rust
use std::cell::UnsafeCell;
use std::sync::atomic::{AtomicBool, Ordering};

/// UnsafeCell の上に安全な抽象化を作る例となる単純なスピンロック。
pub struct SpinLock<T> {
    locked: AtomicBool,
    data: UnsafeCell<T>,
}

pub struct SpinLockGuard<'a, T> {
    lock: &'a SpinLock<T>,
}

impl<T> SpinLock<T> {
    pub const fn new(data: T) -> Self {
        Self {
            locked: AtomicBool::new(false),
            data: UnsafeCell::new(data),
        }
    }

    pub fn lock(&self) -> SpinLockGuard<'_, T> {
        // ロックを獲得するまでスピンする
        while self.locked.compare_exchange_weak(
            false,
            true,
            Ordering::Acquire,
            Ordering::Relaxed,
        ).is_err() {
            std::hint::spin_loop();
        }
        SpinLockGuard { lock: self }
    }
}

impl<T> std::ops::Deref for SpinLockGuard<'_, T> {
    type Target = T;

    fn deref(&self) -> &T {
        // SAFETY: ロックを保持しているので排他アクセスである
        unsafe { &*self.lock.data.get() }
    }
}

impl<T> std::ops::DerefMut for SpinLockGuard<'_, T> {
    fn deref_mut(&mut self) -> &mut T {
        // SAFETY: ロックを保持しているので排他アクセスである
        unsafe { &mut *self.lock.data.get() }
    }
}

impl<T> Drop for SpinLockGuard<'_, T> {
    fn drop(&mut self) {
        self.lock.locked.store(false, Ordering::Release);
    }
}

// SAFETY: ロックにより、同時に 1 つのスレッドしか data にアクセスしない
unsafe impl<T: Send> Sync for SpinLock<T> {}
unsafe impl<T: Send> Send for SpinLock<T> {}
```

## 例 4: ライフタイムを追跡するイテレータ

```rust
use std::marker::PhantomData;

/// ライフタイムを正しく追跡する、生ポインタ範囲のイテレータ。
pub struct PtrIter<'a, T> {
    current: *const T,
    end: *const T,
    _marker: PhantomData<&'a T>,
}

impl<'a, T> PtrIter<'a, T> {
    /// スライスからイテレータを作る。
    pub fn new(slice: &'a [T]) -> Self {
        let ptr = slice.as_ptr();
        Self {
            current: ptr,
            // SAFETY: スライスのポインタに len を足すのは常に有効
            end: unsafe { ptr.add(slice.len()) },
            _marker: PhantomData,
        }
    }
}

impl<'a, T> Iterator for PtrIter<'a, T> {
    type Item = &'a T;

    fn next(&mut self) -> Option<Self::Item> {
        if self.current == self.end {
            None
        } else {
            // SAFETY:
            // - current < end（上で確認済み）
            // - PhantomData<&'a T> により、データが 'a の間生きることが保証される
            let item = unsafe { &*self.current };
            self.current = unsafe { self.current.add(1) };
            Some(item)
        }
    }
}
```

## 例 5: 遅延初期化を伴うビルダーパターン

```rust
use std::mem::MaybeUninit;

/// ちょうど N 個の要素を集めてから配列を生成するビルダー。
pub struct ArrayBuilder<T, const N: usize> {
    data: [MaybeUninit<T>; N],
    count: usize,
}

impl<T, const N: usize> ArrayBuilder<T, N> {
    pub fn new() -> Self {
        Self {
            // SAFETY: MaybeUninit は初期化を必要としない
            data: unsafe { MaybeUninit::uninit().assume_init() },
            count: 0,
        }
    }

    pub fn push(&mut self, value: T) -> Result<(), T> {
        if self.count >= N {
            return Err(value);
        }
        self.data[self.count].write(value);
        self.count += 1;
        Ok(())
    }

    pub fn build(self) -> Option<[T; N]> {
        if self.count != N {
            return None;
        }

        // SAFETY: N 個の要素すべてが初期化されている
        let result = unsafe {
            // self.data の drop を防ぐ（中身をムーブして取り出すため）
            let data = std::ptr::read(&self.data);
            std::mem::forget(self);
            // MaybeUninit の配列を初期化済みの配列に transmute する
            std::mem::transmute_copy::<[MaybeUninit<T>; N], [T; N]>(&data)
        };
        Some(result)
    }
}

impl<T, const N: usize> Drop for ArrayBuilder<T, N> {
    fn drop(&mut self) {
        // 初期化済みの要素だけを drop する
        for i in 0..self.count {
            // SAFETY: 要素 0..count は初期化済み
            unsafe { self.data[i].assume_init_drop(); }
        }
    }
}
```

## 主要パターン

1. **カプセル化**: unsafe を安全な公開 API の背後に隠す
2. **不変条件の維持**: private フィールドで不変条件を保つ
3. **PhantomData**: ポインタのライフタイムと所有権を追跡する
4. **RAII**: クリーンアップに Drop を使う
5. **型状態（typestate）**: 型で有効な状態を表現する

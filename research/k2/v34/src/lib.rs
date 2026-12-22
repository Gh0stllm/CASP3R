include!(concat!(env!("OUT_DIR"), "/engine.rs"));
static ADDRESSES: OnceLock<[Address; 3]> = OnceLock::new();
#[derive(Default)]
struct Scratch {
    weights: usize,
    raw: Vec<u8>,
    inputs: Vec<(i64, i64)>,
    sx: usize,
    sy: usize,
    single: bool,
    input_l1: u128,
    packed: Vec<i64>,
    hot: Vec<u8>,
    common: u32,
    peak: u128,
}

// Count only coefficients processed through the range-certified path.
thread_local! {static SMALL:std::cell::Cell<u64>=const {std::cell::Cell::new(0)};}
#[no_mangle]
pub extern "C" fn take_small() -> u64 {
    SMALL.with(|s| s.replace(0))
}

fn lower(i: &mut Interpreter, ctx: &mut Context<Scratch, Db>) {
    if i.program_counter() != 0x86a
        || i.contract.target_address != addr(128)
        || !dot(i, &mut ctx.external)
    {
        jumpdest_or_nop(i, ctx);
    }
}
fn read(b: &[u8], n: usize) -> usize {
    u64::from_be_bytes(b[n + 24..n + 32].try_into().unwrap()) as usize
}
fn value(mem: &[u8], k: usize) -> i128 {
    i64::from_be_bytes(mem[k..k + 8].try_into().unwrap()) as i128
}
fn lanes(mem: &[u8], p: usize) -> (i128, i128) {
    let a = i128::from_be_bytes(mem[p + 16..p + 32].try_into().unwrap());
    let b = i128::from_be_bytes(mem[p..p + 16].try_into().unwrap()).wrapping_add((a < 0) as i128);
    (a, b)
}
// Only enter at the first iteration in the pinned Span runtime. The original
// code handles authentication, packing and all non-projection work. The hook includes the exact tail.
fn dot(i: &mut Interpreter, ctx: &mut Scratch) -> bool {
    let m = i.shared_memory.context_memory();
    let stack = i.stack.data_mut();
    let n = stack.len();
    if m.len() < 135168 || n < 12 || n > 980 {
        return false;
    }
    let ptr = |k: usize| stack[n - k].as_limbs()[0] as usize;
    let x = ptr(1);
    let mut p = ptr(3);
    let w = ptr(2);
    let buf = ptr(7);
    let r = ptr(10) & 255;
    let offset = read(m, 0xa0);
    let out = read(m, 0xe0);
    if !matches!((w, r), (1536, 32) | (2048, 32) | (5120, 8))
        || x < 32
        || x + 32 * w > m.len()
        || x != ptr(8) + 32
        || read(m, x - 32) != w
        || buf + 36 > m.len()
        || p != buf + 36
        || offset > 64256
        || out >= m.len()
    {
        return false;
    }
    let dst = out + 32 + offset * 32;
    let end = buf + 32 + read(m, buf);
    let base_end = p + w * r * 11 / 8;
    let short = u16::from_be_bytes([m[buf + 32], m[buf + 33]]) as usize;
    let literal = u16::from_be_bytes([m[buf + 34], m[buf + 35]]) as usize;
    if dst + 32 * r > m.len()
        || base_end + short + literal != end
        || end + 32 > m.len()
        || short % 8 != 0
        || literal % 4 != 0
    {
        return false;
    }
    // cost30.py measures through the first literal loop test, excluded.
    let strip = if r == 8 { 2610 } else { 9332 };
    let gas = ((w / 8) * strip + 712 * (short / 8) + 248 * (literal / 4) + 125) as u64;
    if gas > i.gas.remaining() {
        return false;
    }
    let mut sums = [(0i128, 0i128); 32];
    if m[dst..dst + 32 * r].iter().any(|&b| b != 0) {
        return false;
    }
    // Cache only on byte equality. Both components must fit exactly after
    // removing common trailing zeroes. Otherwise use the standard opcode loop.
    let raw = &m[x..x + 32 * w];
    if ctx.raw != raw {
        ctx.raw.clear();
        ctx.inputs.clear();
        let (mut ox, mut oy) = (0i128, 0i128);
        for j in (x..x + 32 * w).step_by(32) {
            let (a, b) = lanes(m, j);
            ox |= a;
            oy |= b;
        }
        ctx.sx = ox.trailing_zeros().min(63) as usize;
        ctx.single = oy == 0;
        ctx.sy = oy.trailing_zeros().min(63) as usize;
        for j in (x..x + 32 * w).step_by(32) {
            let (a, b) = lanes(m, j);
            let Ok(l) = i64::try_from(a >> ctx.sx) else {
                return false;
            };
            let Ok(h) = i64::try_from(b >> ctx.sy) else {
                return false;
            };
            ctx.inputs.push((l, h));
        }
        let mut l0 = 0u128;
        let mut l1 = 0u128;
        for &(a, b) in &ctx.inputs {
            l0 += a.unsigned_abs() as u128;
            l1 += b.unsigned_abs() as u128;
        }
        ctx.input_l1 = l0.max(l1);
        ctx.raw.extend_from_slice(raw);
    }
    // Exact power-of-two factor shared by all 2016 common weights.
    // Recompute on any byte change. This cache is per execution only.
    let palette = &m[1024..65536];
    if !cfg!(feature = "wide") && ctx.hot != palette {
        ctx.hot.clear();
        ctx.packed.resize(2048, 0);
        let mut bits = 0i64;
        for j in 32..2048 {
            let v = value(m, j * 32 + 24) as i64;
            bits |= v;
            ctx.packed[j] = v;
        }
        ctx.common = bits.trailing_zeros().min(63);
        ctx.peak = 0;
        for v in &mut ctx.packed[32..] {
            *v >>= ctx.common;
            ctx.peak = ctx.peak.max(v.unsigned_abs() as u128);
        }
        ctx.hot.extend_from_slice(palette);
    }
    // Every partial dot product is bounded by max|w| times sum|x|.
    if !cfg!(feature = "wide") && ctx.peak.saturating_mul(ctx.input_l1) <= i64::MAX as u128 {
        let table: &[i64; 2048] = ctx.packed.as_slice().try_into().unwrap();
        let mut folded = [(0i64, 0i64); 32];
        for vals in ctx.inputs.chunks_exact(8) {
            let inputs: &[(i64, i64); 8] = vals.try_into().unwrap();
            for pair in folded[..r].iter_mut() {
                let block = u128::from_be_bytes(m[p..p + 16].try_into().unwrap());
                p += 11;
                let mut a = 0i64;
                let mut b = 0i64;
                for k in 0..8 {
                    let index = ((block >> (117 - 11 * k)) as usize) & 2047;
                    if index < 32 {
                        return false;
                    }
                    let w = table[index];
                    a += w * inputs[k].0;
                    if !ctx.single {
                        b += w * inputs[k].1;
                    }
                }
                pair.0 += a;
                pair.1 += b;
            }
        }
        for j in 0..r {
            sums[j] = (
                (folded[j].0 as i128) << ctx.common,
                (folded[j].1 as i128) << ctx.common,
            );
        }
    } else {
        for vals in ctx.inputs.chunks_exact(8) {
            for pair in sums[..r].iter_mut() {
                let block = u128::from_be_bytes(m[p..p + 16].try_into().unwrap());
                p += 11;
                if ctx.single {
                    for k in 0..8 {
                        let idx = ((block >> (112 - 11 * k)) as usize) & 65504;
                        if idx < 1024 {
                            return false;
                        }
                        pair.0 += value(m, idx + 24) * vals[k].0 as i128;
                    }
                    continue;
                }
                for k in 0..8 {
                    let idx = ((block >> (112 - 11 * k)) as usize) & 65504;
                    if idx < 1024 {
                        return false;
                    }
                    let coeff = value(m, idx + 24);
                    pair.0 += coeff * vals[k].0 as i128;
                    pair.1 += coeff * vals[k].1 as i128;
                }
            }
        }
    }
    let mut idx = 0;
    for rec in m[base_end..base_end + short].chunks_exact(2) {
        let code = u16::from_be_bytes([rec[0], rec[1]]) as usize;
        idx += code >> 7;
        if idx >= r * w {
            return false;
        }
        let pos = 131072 + (code & 127) * 32 + 24;
        let (a, b) = ctx.inputs[idx % w];
        let v = value(m, pos);
        let s = &mut sums[idx / w];
        let Some(l) = s.0.checked_add(a as i128 * v) else {
            return false;
        };
        let Some(h) = s.1.checked_add(b as i128 * v) else {
            return false;
        };
        *s = (l, h);
    }
    for rec in m[base_end + short..end].chunks_exact(4) {
        let idx = u16::from_be_bytes([rec[0], rec[1]]) as usize;
        let pos = 65536 + u16::from_be_bytes([rec[2], rec[3]]) as usize;
        if idx >= r * w || pos > 65536 + 54256 {
            return false;
        }
        let (a, b) = ctx.inputs[idx % w];
        let v = value(m, pos);
        let s = &mut sums[idx / w];
        let Some(l) = s.0.checked_add(a as i128 * v) else {
            return false;
        };
        let Some(h) = s.1.checked_add(b as i128 * v) else {
            return false;
        };
        *s = (l, h);
    }
    for (j, &(a, b)) in sums[..r].iter().enumerate() {
        let at = dst + 32 * j;
        let low = U256::from_limbs([
            a as u64,
            (a >> 64) as u64,
            (a >> 127) as u64,
            (a >> 127) as u64,
        ]);
        let high = U256::from_limbs([0, 0, b as u64, (b >> 64) as u64]);
        let whole = low
            .wrapping_shl(ctx.sx)
            .wrapping_add(high.wrapping_shl(ctx.sy));
        i.shared_memory.set(at, &whole.to_be_bytes::<32>());
    }
    // The empty literal loop expects (p, width, end) at the stack top.
    stack[n - 3] = U256::from(end);
    stack[n - 1] = U256::from(end);
    if !cfg!(feature = "wide") && ctx.peak.saturating_mul(ctx.input_l1) <= i64::MAX as u128 {
        SMALL.with(|s| s.set(s.get() + (r * w) as u64));
    }
    ctx.weights += r * w;
    assert!(i.gas.record_cost(gas));
    i.instruction_pointer = unsafe { i.bytecode.as_ptr().add(0x89a) };
    true
}

// One in-process session, exclusively used by the serialized loopback harness.
// Materialize simulated LOG1 records as STOP-prefixed code for the next read.
const KV_BASE: u64 = 0x7000000;
const KV_SIZE: usize = 12288;
const LAYERS: usize = 28;
const WINDOW: usize = 8192;
struct Prefix {
    pages: Vec<AccountInfo>,
    roots: Vec<B256>,
}
static PREFIX: std::sync::RwLock<Prefix> = std::sync::RwLock::new(Prefix {
    pages: Vec::new(),
    roots: Vec::new(),
});

fn cached(a: Address) -> Option<AccountInfo> {
    let bytes = a.as_slice();
    if bytes[..12] != [0; 12] {
        return None;
    }
    let index = u64::from_be_bytes(bytes[12..].try_into().ok()?).checked_sub(KV_BASE)?;
    if index >= (WINDOW * LAYERS) as u64 {
        return None;
    }
    PREFIX.read().ok()?.pages.get(index as usize).cloned()
}
fn capture(input: &[u8], logs: &[revm::primitives::Log]) -> bool {
    let Ok(mut cache) = PREFIX.write() else {
        return false;
    };
    let start = cache.roots.len();
    if input.len() < 36
        || input[4..36] != U256::from(start).to_be_bytes::<32>()
        || logs.is_empty()
        || logs.len() > 32
        || start + logs.len() > WINDOW
        || logs.iter().any(|l| {
            l.address != addr(130)
                || l.data.topics().len() != 1
                || l.data.data.len() != LAYERS * KV_SIZE
        })
    {
        return false;
    }
    let mut page = [0u8; KV_SIZE + 1];
    for l in logs {
        for row in l.data.data.chunks_exact(KV_SIZE) {
            page[1..].copy_from_slice(row);
            cache.pages.push(account(&page));
        }
        cache.roots.push(l.data.topics()[0]);
    }
    true
}

/// # Safety
/// The harness supplies a writable 32-byte output buffer between requests.
#[no_mangle]
pub unsafe extern "C" fn kv_trim(n: usize, out: *mut u8) -> bool {
    let Ok(mut cache) = PREFIX.write() else {
        return false;
    };
    if out.is_null() || n > cache.roots.len() {
        return false;
    }
    cache.pages.truncate(n * LAYERS);
    cache.roots.truncate(n);
    let root = cache.roots.last().copied().unwrap_or_default();
    std::ptr::copy_nonoverlapping(root.as_slice().as_ptr(), out, 32);
    true
}

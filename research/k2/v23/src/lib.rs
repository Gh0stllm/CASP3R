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
}

fn lower(i: &mut Interpreter, ctx: &mut Context<Scratch, Db>) {
    if i.program_counter() != 0x7bc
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
// Only enter at the first iteration in the pinned Dense runtime. The original
// code handles authentication, packing, all other loops and every exception.
fn dot(i: &mut Interpreter, ctx: &mut Scratch) -> bool {
    let m = i.shared_memory.context_memory();
    let stack = i.stack.data_mut();
    let n = stack.len();
    if m.len() < 55328 || n < 2 || n > 990 {
        return false;
    }
    let x = read(m, 0x180) + 32;
    let w = read(m, x - 32);
    let r = read(m, 0x200) & 255;
    let dst = read(m, 0xc0) + 32 + read(m, 0x100) * 32;
    let buf = read(m, 0x1a0);
    let mut p = read(m, 0x220);
    if !matches!((w, r), (1536, 32) | (2048, 32) | (5120, 8))
        || stack[n - 1] != U256::from(x)
        || x + 32 * w > m.len()
        || dst + 32 * r > m.len()
        || buf + 32 > m.len()
        || p != buf + 36
    {
        return false;
    }
    let end = buf + 32 + read(m, buf);
    let base_end = p + w * r * 11 / 8;
    if base_end > end || end + 32 > m.len() || (end - base_end) % 4 != 0 {
        return false;
    }
    let gas = ((w / 8) * (277 + 408 * r) + 257 * ((end - base_end) / 4)) as u64;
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
        ctx.raw.extend_from_slice(raw);
    }
    for vals in ctx.inputs.chunks_exact(8) {
        for pair in sums[..r].iter_mut() {
            let block = u128::from_be_bytes(m[p..p + 16].try_into().unwrap());
            p += 11;
            if ctx.single {
                for k in 0..8 {
                    let idx = ((block >> (114 - 11 * k)) as usize) & 16376;
                    if idx < 1024 {
                        return false;
                    }
                    pair.0 += value(m, idx) * vals[k].0 as i128;
                }
                continue;
            }
            for k in 0..8 {
                let idx = ((block >> (114 - 11 * k)) as usize) & 16376;
                if idx < 1024 {
                    return false;
                }
                let coeff = value(m, idx);
                pair.0 += coeff * vals[k].0 as i128;
                pair.1 += coeff * vals[k].1 as i128;
            }
        }
    }
    for rec in m[base_end..end].chunks_exact(4) {
        let idx = u16::from_be_bytes([rec[0], rec[1]]) as usize;
        let pos = u16::from_be_bytes([rec[2], rec[3]]) as usize;
        if idx >= r * w || !(16384..=55280).contains(&pos) || pos % 8 != 0 {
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
    i.shared_memory
        .set(0x220, &U256::from(end).to_be_bytes::<32>());
    stack[n - 1] = U256::from(x + 32 * w);
    ctx.weights += r * w;
    assert!(i.gas.record_cost(gas));
    i.instruction_pointer = unsafe { i.bytecode.as_ptr().add(0x7bb) };
    true
}

// Non-consensus stopwatch. Observe the existing GAS opcodes at entry
// and each completed prefill pair or decode position. Delegate GAS unchanged.
use std::cell::RefCell;
use std::time::Instant;
thread_local! {static TIMES:RefCell<Vec<Instant>>=RefCell::new(Vec::new());}
fn tick(i: &mut Interpreter, host: &mut Context<Scratch, Db>) {
    if i.contract.target_address == addr(130) {
        match i.program_counter() {
            0x9a => TIMES.with(|t| {
                let mut v = t.borrow_mut();
                v.clear();
                v.push(Instant::now());
            }),
            0x337 => TIMES.with(|t| t.borrow_mut().push(Instant::now())),
            _ => (),
        }
    }
    revm_interpreter::instructions::system::gas(i, host);
}
#[no_mangle]
pub extern "C" fn elapsed(k: usize) -> f64 {
    TIMES.with(|t| {
        let v = t.borrow();
        if k >= v.len() {
            return -1.0;
        }
        (v[k] - v[0]).as_secs_f64()
    })
}

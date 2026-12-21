// Read-only local EVM for the exact K2 v15 fixture. The optional loop lowering
// only applies inside the pinned Pages runtime, after the Solidity proof checks.
use rayon::prelude::*;
use revm::{
    primitives::{
        AccountInfo, Address, Bytecode, Bytes, ExecutionResult, SpecId, TxKind, B256, U256,
    },
    Context, Database, Evm,
};
use revm_interpreter::{instructions::control::jumpdest_or_nop, Interpreter};
use sha2::{Digest, Sha256};
use std::{collections::HashMap, convert::Infallible, slice, sync::OnceLock};
type State = HashMap<Address, AccountInfo>;
static STATE: OnceLock<State> = OnceLock::new();
const ADDRESS: u8 = 0x80;
const RUNTIME: &str = "075ae0f80271064394f7e00c9528bb841daace09c61c5f479b43ed6795002d35";
struct Db(&'static State);
impl Database for Db {
    type Error = Infallible;
    fn basic(&mut self, a: Address) -> Result<Option<AccountInfo>, Self::Error> {
        Ok(self.0.get(&a).cloned())
    }
    fn code_by_hash(&mut self, _: B256) -> Result<Bytecode, Self::Error> {
        unreachable!("inline code")
    }
    fn storage(&mut self, _: Address, _: U256) -> Result<U256, Self::Error> {
        Ok(U256::ZERO)
    }
    fn block_hash(&mut self, _: u64) -> Result<B256, Self::Error> {
        Ok(B256::ZERO)
    }
}
fn account(b: &[u8]) -> AccountInfo {
    let code = Bytecode::new_legacy(Bytes::copy_from_slice(b));
    let hash = code.hash_slow();
    AccountInfo::new(
        U256::ZERO,
        1,
        hash,
        revm_interpreter::analysis::to_analysed(code),
    )
}
fn addr(i: u64) -> Address {
    let mut a = Address::ZERO;
    a.0 .0[12..].copy_from_slice(&i.to_be_bytes());
    a
}
#[repr(C)]
pub struct Entry {
    address: u64,
    data: *const u8,
    len: usize,
}
// Caller keeps the immutable buffers alive through setup.
unsafe impl Sync for Entry {}
#[no_mangle]
pub unsafe extern "C" fn init(entries: *const Entry, n: usize) -> bool {
    let entries = slice::from_raw_parts(entries, n);
    if STATE.get().is_some() || n < 3 || n > 100000 {
        return false;
    }
    let state: State = entries
        .par_iter()
        .map(|e| {
            let b = slice::from_raw_parts(e.data, e.len);
            if e.address == ADDRESS as u64 {
                assert_eq!(format!("{:x}", Sha256::digest(b)), RUNTIME);
            }
            let info = if e.address >= 0x1000000 {
                let mut stop = Vec::with_capacity(e.len + 1);
                stop.push(0);
                stop.extend_from_slice(b);
                account(&stop)
            } else {
                account(b)
            };
            (addr(e.address), info)
        })
        .collect();
    #[cfg(target_os = "macos")]
    if std::env::var("MEMO_PAGES").as_deref() == Ok("1") {
        init_pages(&state);
    }
    state.len() == n && state.contains_key(&addr(128)) && STATE.set(state).is_ok()
}

#[derive(Default)]
struct Scratch {
    weights: usize,
    activation: Vec<(i64, i64)>,
}
fn lower(interp: &mut Interpreter, host: &mut Context<Scratch, Db>) {
    // JUMPDEST dispatch has advanced PC by one. At any unsupported location,
    // including the loop exit and low-gas cases, use standard dispatch.
    if interp.program_counter() != 0x3e6
        || interp.contract.target_address != Address::with_last_byte(ADDRESS)
        || !try_lower(interp, &mut host.external)
    {
        jumpdest_or_nop(interp, host)
    }
}
fn try_lower(i: &mut Interpreter, ctx: &mut Scratch) -> bool {
    let stack = i.stack.data_mut();
    let n = stack.len();
    if n < 14 || n > 1000 {
        return false;
    }
    let at = |depth: usize| stack[n - depth].as_limbs()[0] as usize;
    let x = at(1);
    let p = at(4);
    let tab = at(14) + 32;
    let end = at(10) + at(11) + 32;
    if end <= x || (end - x) % 1024 != 0 || stack[n - 2] != U256::ZERO {
        return false;
    }
    let width = (end - x) / 32;
    let mem = i.shared_memory.context_memory();
    if ![1536, 2048, 5120].contains(&width)
        || end > mem.len()
        || p + 2 * width + 30 > mem.len()
        || tab + 524288 + 24 > mem.len()
    {
        return false;
    }
    let gas = 2148 * (width as u64 / 32);
    if gas > i.gas.remaining() {
        return false;
    }
    // Each call has one immutable activation buffer. The original v15 input
    // loop enforces the signed 61-bit bound before reaching this point.
    if ctx.activation.is_empty() {
        ctx.activation.reserve(width);
        for pair in mem[x..end].chunks_exact(32) {
            let a = i64::from_be_bytes(pair[24..].try_into().unwrap());
            let b = i64::from_be_bytes(pair[8..16].try_into().unwrap()) + ((a < 0) as i64);
            ctx.activation.push((a, b));
        }
    }
    if ctx.activation.len() != width {
        return false;
    }
    let table = &mem[tab..tab + 524288];
    let mut low = 0i128;
    let mut high = 0i128;
    for (w, &(a, b)) in mem[p..p + width * 2]
        .chunks_exact(2)
        .zip(ctx.activation.iter())
    {
        let off = u16::from_be_bytes([w[0], w[1]]) as usize * 8;
        let value = i64::from_be_bytes(table[off..off + 8].try_into().unwrap()) as i128;
        low += value * a as i128;
        high += value * b as i128;
    }
    let v = low as u128;
    let t = high.wrapping_sub((low < 0) as i128) as u128;
    stack[n - 1] = U256::from(end);
    stack[n - 2] = U256::from_limbs([v as u64, (v >> 64) as u64, t as u64, (t >> 64) as u64]);
    stack[n - 4] = U256::from(p + 2 * width);
    ctx.weights += width;
    assert!(i.gas.record_cost(gas));
    // Resume the exact bytecode at the final loop condition.
    i.instruction_pointer = unsafe { i.bytecode.as_ptr().add(0x3e5) };
    true
}
#[no_mangle]
pub unsafe extern "C" fn run(
    to: u64,
    data: *const u8,
    len: usize,
    limit: u64,
    fast: bool,
    out: *mut u8,
    cap: usize,
    stats: *mut u64,
) -> i64 {
    let Some(state) = STATE.get() else { return -4 };
    if !(128..=130).contains(&to) || len > 2_000_000 || limit > 500_000_000 {
        return -5;
    }
    let input = Bytes::copy_from_slice(slice::from_raw_parts(data, len));
    let mut evm = Evm::builder()
        .with_db(Db(state))
        .with_external_context(Scratch::default())
        .with_spec_id(SpecId::PRAGUE)
        .append_handler_register_box(Box::new(move |h| {
            if fast && to == 128 {
                h.instruction_table.insert(0x5b, lower);
                #[cfg(target_os = "macos")]
                {
                    use revm::{precompile::Precompile, ContextPrecompile};
                    use std::sync::Arc;
                    let set = h.pre_execution.load_precompiles();
                    h.pre_execution.load_precompiles = Arc::new(move || {
                        let mut compiled = set.clone();
                        compiled.extend([(
                            addr(2),
                            ContextPrecompile::Ordinary(Precompile::Standard(apple_hash)),
                        )]);
                        compiled
                    });
                }
            }
        }))
        .build();
    evm.cfg_mut().chain_id = 31337;
    let tx = evm.tx_mut();
    tx.transact_to = TxKind::Call(addr(to));
    tx.gas_limit = limit;
    tx.data = input;
    let Ok(ans) = evm.transact() else { return -1 };
    *stats = ans.result.gas_used();
    *stats.add(1) = evm.context.external.weights as u64;
    let (status, buf) = match ans.result {
        ExecutionResult::Success { output, .. } => (0, output.into_data()),
        ExecutionResult::Revert { output, .. } => (1, output),
        ExecutionResult::Halt { .. } => (2, Bytes::new()),
    };
    *stats.add(2) = status;
    if buf.len() > cap {
        return -2;
    }
    std::ptr::copy_nonoverlapping(buf.as_ptr(), out, buf.len());
    buf.len() as i64
}

// Same SHA-256 precompile and gas schedule, using the macOS system implementation.
#[cfg(target_os = "macos")]
fn apple_hash(input: &Bytes, gas_limit: u64) -> revm::precompile::PrecompileResult {
    use revm::precompile::{calc_linear_cost_u32, Error};
    use revm::primitives::PrecompileOutput;
    extern "C" {
        fn CC_SHA256(input: *const u8, length: u32, output: *mut u8) -> *mut u8;
    }
    let Ok(length) = u32::try_from(input.len()) else {
        return revm::precompile::hash::sha256_run(input, gas_limit);
    };
    let cost = calc_linear_cost_u32(input.len(), 60, 12);
    if gas_limit < cost {
        return Err(Error::OutOfGas.into());
    }
    if input.len() >= 4096 {
        if let Some(page) = PAGES.get().and_then(|t| t.get(&prefix(input))) {
            if page.matches(input) {
                return Ok(PrecompileOutput::new(cost, page.digest.clone()));
            }
        }
    }
    let mut digest = [0u8; 32];
    let p = unsafe { CC_SHA256(input.as_ptr(), length, digest.as_mut_ptr()) };
    if p.is_null() {
        return revm::precompile::hash::sha256_run(input, gas_limit);
    }
    Ok(PrecompileOutput::new(cost, Bytes::copy_from_slice(&digest)))
}

// Retain references to immutable code shards. The prefix is only a lookup
// accelerator. Every byte, including the last, must match to reuse a digest.
#[cfg(target_os = "macos")]
struct Page {
    parts: Vec<Bytes>,
    digest: Bytes,
}
#[cfg(target_os = "macos")]
impl Page {
    fn matches(&self, mut input: &[u8]) -> bool {
        for shard in &self.parts {
            if !input.starts_with(shard.as_ref()) {
                return false;
            }
            input = &input[shard.len()..];
        }
        input.is_empty()
    }
}
#[cfg(target_os = "macos")]
type Key = (usize, [u8; 16]);
#[cfg(target_os = "macos")]
static PAGES: OnceLock<HashMap<Key, Page>> = OnceLock::new();
#[cfg(target_os = "macos")]
fn prefix(b: &[u8]) -> Key {
    (b.len(), b[..16].try_into().unwrap())
}
#[cfg(target_os = "macos")]
fn init_pages(state: &State) {
    let pages: HashMap<_, _> = (0..=8028u64)
        .into_par_iter()
        .filter_map(|i| {
            let base = if i == 8028 {
                0x2000000
            } else {
                0x1000000 + i * 16
            };
            let mut parts = vec![];
            let mut buf = Vec::with_capacity(245760);
            for j in 0..if i == 8028 { 22 } else { 16 } {
                let Some(info) = state.get(&addr(base + j)) else {
                    break;
                };
                let part = info.code.as_ref()?.original_bytes().slice(1..);
                buf.extend_from_slice(&part);
                parts.push(part);
            }
            if buf.len() < 4096 {
                return None;
            }
            let input = Bytes::from(buf);
            let digest = apple_hash(&input, u64::MAX).ok()?.bytes;
            Some((prefix(&input), Page { parts, digest }))
        })
        .collect();
    eprintln!("Immutable SHA-256 entries {}", pages.len());
    assert!(PAGES.set(pages).is_ok());
}

#[cfg(all(test, target_os = "macos"))]
mod tests {
    use super::*;
    #[test]
    fn memo_requires_exact_bytes_and_full_gas() {
        let input = Bytes::from(vec![17u8; 8192]);
        let cost = 60 + 12 * 256;
        let digest = apple_hash(&input, cost).unwrap().bytes;
        let page = Page {
            parts: vec![input.slice(..4095), input.slice(4095..)],
            digest: digest.clone(),
        };
        assert!(PAGES.set(HashMap::from([(prefix(&input), page)])).is_ok());
        assert!(apple_hash(&input, cost - 1).is_err());
        let r = apple_hash(&input, cost).unwrap();
        assert_eq!(r.gas_used, cost);
        assert_eq!(r.bytes, digest);
        for k in [16, 4094, 4095, 8191] {
            let mut v = input.to_vec();
            v[k] ^= 1;
            assert_eq!(prefix(&input), prefix(&v));
            let b = Bytes::from(v);
            assert_eq!(
                apple_hash(&b, cost).unwrap().bytes,
                revm::precompile::hash::sha256_run(&b, cost).unwrap().bytes
            );
        }
    }
}

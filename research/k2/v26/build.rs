// Reuse the v16 private, read-only revm harness and limit the hook to Dense.
use std::{env, fs, path::PathBuf};
fn main() {
    let src = "../v16/src/lib.rs";
    println!("cargo:rerun-if-changed={src}");
    let s = fs::read_to_string(src).unwrap();
    let mut b = s[..s.find("    #[cfg(target_os = \"macos\")]").unwrap()].to_string();
    b=b.replace("075ae0f80271064394f7e00c9528bb841daace09c61c5f479b43ed6795002d35",
             "1a259bb20d3c24964dfec4c8bb063347d811a4938d7ef3be6cf391a8e68baf18")
    .replace("fn addr(i: u64) -> Address {", "fn addr(i: u64) -> Address { if (128..=130).contains(&i) {return ADDRESSES.get().unwrap()[(i-128) as usize];}")
    .replace("fn init(entries:","fn init(addresses:*const u8, entries:")
    .replace("let entries = slice::", "if ADDRESSES.set(std::array::from_fn(|j| Address::from_slice(slice::from_raw_parts(addresses.add(j*20),20)))).is_err(){return false;} let entries = slice::");
    b.push_str("state.len()==n && state.contains_key(&addr(128)) && STATE.set(state).is_ok() }\n");
    b.push_str(
        &s[s.find("#[no_mangle]\npub unsafe extern \"C\" fn run")
            .unwrap()..s.find("    if input.len() >= 4096").unwrap()],
    );
    b.push_str(
        &s[s.find("    let mut digest = [0u8; 32];").unwrap()
            ..s.find("// Retain references").unwrap()],
    );
    b = b
        .replace("500_000_000", "2_000_000_000_000")
        .replace("fast && to == 128", "fast && (to==128 || to==130)");
    b = b.replace(
        "h.instruction_table.insert(0x5b, lower);",
        "h.instruction_table.insert(0x5b, lower); h.instruction_table.insert(0x5a, tick);",
    );
    fs::write(
        PathBuf::from(env::var("OUT_DIR").unwrap()).join("engine.rs"),
        b,
    )
    .unwrap();
}

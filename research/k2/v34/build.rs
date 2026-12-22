// Reuse the v16 private, read-only revm harness and limit the hook to Span.
use std::{env, fs, path::PathBuf};
fn main() {
    let src = "../v16/src/lib.rs";
    println!("cargo:rerun-if-changed={src}");
    let s = fs::read_to_string(src).unwrap();
    let mut b = s[..s.find("    #[cfg(target_os = \"macos\")]").unwrap()].to_string();
    b=b.replace("075ae0f80271064394f7e00c9528bb841daace09c61c5f479b43ed6795002d35",
             "eb43493115595fab9369541f075440ec2ed278ac5fb6f7505b854bbcd82c495d")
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
        .replace("500_000_000", "9_000_000_000_000")
        .replace("fast && to == 128", "fast && (to==128 || to==130)");
    for (pattern, replacement) in [
        ("len > 2_000_000", "len > 14_000_000"),
        (
            "Ok(self.0.get(&a).cloned())",
            "Ok(self.0.get(&a).cloned().or_else(|| cached(a)))",
        ),
        (
            "    *stats = ans.result.gas_used();",
            r#"    if to == 130 && ans.result.is_success() && !capture(&input,ans.result.logs()) {return -6;}
    *stats = ans.result.gas_used();"#,
        ),
        ("tx.data = input;", "tx.data = input.clone();"),
    ] {
        assert_eq!(b.matches(pattern).count(), 1);
        b = b.replace(pattern, replacement);
    }
    fs::write(
        PathBuf::from(env::var("OUT_DIR").unwrap()).join("engine.rs"),
        b,
    )
    .unwrap();
}

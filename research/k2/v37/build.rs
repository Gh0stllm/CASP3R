// Reuse the v16 private, read-only revm harness and limit the hook to Span.
use std::{env, fs, path::PathBuf};
fn main() {
    let src = "../v16/src/lib.rs";
    println!("cargo:rerun-if-changed={src}");
    let s = fs::read_to_string(src).unwrap();
    let mut b = s[..s.find("    #[cfg(target_os = \"macos\")]").unwrap()].to_string();
    b=b.replace("075ae0f80271064394f7e00c9528bb841daace09c61c5f479b43ed6795002d35",
             "0f583a9ae0cbc66cc7fa7a9499ee3ba8278eac0de12ae2bc57bcffa1bd59bd60")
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
        .replace("len > 2_000_000", "len > 32_000_000")
        .replace("fast && to == 128", "fast && (to==128 || to==130)");
    let parent = "../v33/src/lib.rs";
    println!("cargo:rerun-if-changed={parent}");
    let old = fs::read_to_string(parent).unwrap();
    let rate = "if r == 8 { 2610 } else { 9332 }";
    assert_eq!(old.matches(rate).count(), 1);
    fs::write(
        PathBuf::from(env::var("OUT_DIR").unwrap()).join("hook.rs"),
        old.replace(rate, "if r == 8 { 2177 } else { 8200 }")
           .replace("712 * (short / 8)", "544 * (short / 8)")
           .replace("248 * (literal / 4) + 125", "248 * (literal / 4) + if r == 8 {347} else {430}"),
    )
    .unwrap();
    fs::write(
        PathBuf::from(env::var("OUT_DIR").unwrap()).join("engine.rs"),
        b,
    )
    .unwrap();
}

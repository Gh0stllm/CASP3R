// Reuse the v16 interpreter, scoped to the v17 workspace. Rebuild if it changes.
use std::{env, fs, path::PathBuf};
fn main() {
    let file = "../v16/src/lib.rs";
    println!("cargo:rerun-if-changed={file}");
    let mut src = fs::read_to_string(file).unwrap();
    let hook = "h.instruction_table.insert(0x5b, lower);";
    assert_eq!(src.matches(hook).count(), 1);
    assert_eq!(src.matches("if fast && to == 128").count(), 1);
    src = src
        .replace(
            "if fast && to == 128",
            "if fast && (to == 128 || to == 130)",
        )
        .replace(
            hook,
            &format!("{hook}\n h.instruction_table.insert(0xfa, on_static_call);"),
        );
    fs::write(
        PathBuf::from(env::var("OUT_DIR").unwrap()).join("engine.rs"),
        src,
    )
    .unwrap();
}

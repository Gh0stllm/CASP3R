include!(concat!(env!("OUT_DIR"), "/engine.rs"));

// Each projection subcall can supply a different activation, even when its
// width matches the previous one. Never carry scratch values across frames.
fn on_static_call(i: &mut Interpreter, host: &mut Context<Scratch, Db>) {
    if i.contract.target_address == addr(130) {
        host.external.activation.clear();
    }
    revm_interpreter::instructions::contract::static_call::<_, revm::primitives::PragueSpec>(
        i, host,
    );
}

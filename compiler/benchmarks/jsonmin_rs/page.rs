// Browser twin of benchmarks/jsonmin.py for wasm32-unknown-unknown with wasm-bindgen (XAX_BENCHMARKS.md 15.0f): the
// parser of `jsonmin.rs`; the document is the body's text when the module starts, and the result replaces it. A
// baseline arm: this is the one place where Rust is allowed.
mod parser;

use parser::{minify, CAPACITY};
use wasm_bindgen::prelude::*;

#[wasm_bindgen(start)]
pub fn start() {
    let body = web_sys::window().and_then(|window| window.document()).and_then(|document| document.body()).expect("a page");
    let input = body.text_content().unwrap_or_default();
    let out = if input.len() > CAPACITY {
        Vec::new()
    } else {
        minify(input.as_bytes()).unwrap_or_else(|position| format!("jsonmin: invalid JSON at byte {position}\n").into_bytes())
    };
    // The input is UTF-8, and the output copies whole sequences of it or is ASCII.
    body.set_text_content(Some(unsafe { std::str::from_utf8_unchecked(&out) }));
}

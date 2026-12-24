// Rust twin of benchmarks/jsonmin.py and jsonmin_c/jsonmin.c: same contract, same algorithm (recursive descent,
// 512-deep limit, 16 MiB input capacity, unbuffered descriptors 0 and 1), for measurement only (XAX_BENCHMARKS.md
// 15.0e). A baseline arm: this is the one place where Rust is allowed.
use std::fs::File;
use std::io::{Read, Write};
use std::mem::ManuallyDrop;
use std::os::fd::FromRawFd;
use std::process::ExitCode;

mod parser;
use parser::{minify, CAPACITY};

fn main() -> ExitCode {
    // Descriptors 0 and 1 belong to the process: never closed here.
    let (mut stdin, mut stdout) = unsafe { (ManuallyDrop::new(File::from_raw_fd(0)), ManuallyDrop::new(File::from_raw_fd(1))) };
    let mut input = vec![0u8; CAPACITY + 1];
    let mut length = 0;
    loop {
        match stdin.read(&mut input[length..]) {
            Ok(0) => break,
            Ok(n) => length += n,
            Err(_) => return ExitCode::from(2),
        }
        if length > CAPACITY {
            return ExitCode::from(2);
        }
    }
    match minify(&input[..length]) {
        Err(position) => {
            eprintln!("jsonmin: invalid JSON at byte {}", position);
            ExitCode::from(1)
        }
        Ok(out) if stdout.write_all(&out).is_err() => ExitCode::from(2),
        Ok(_) => ExitCode::SUCCESS,
    }
}

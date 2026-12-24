// The timed harness of XAX_BENCHMARKS.md 15.0e, for Node with no packages. JavaScript because node:wasi is the runtime
// under test and an XAX host program cannot start processes (15.0b "Host logic"). For measurement only.
//   node wasi_jsonmin.js <modules> <document> <reference output> <evidence.json> [rounds] [warm-up]
// <modules> holds xax.wasm, clang_wasi.wasm, rustc_wasi.wasm and null.wasm.
"use strict";
const fs = require("fs"), path = require("path"), os = require("os"), crypto = require("crypto"), { spawnSync } = require("child_process");
const FLAGS = ["--no-warnings", "--no-turbo-fast-api-calls", "--stack-size=2000"];
// The program of every sample: the command of 15.0e, which also reports the process's peak working set in KiB.
const RUNNER = `const{WASI}=require('node:wasi'),fs=require('fs');const w=new WASI({version:'preview1',args:['jsonmin'],returnOnExit:true});
const m=new WebAssembly.Module(fs.readFileSync(process.argv[1]));process.exitCode=w.start(new WebAssembly.Instance(m,w.getImportObject()));
fs.writeSync(2,String(process.resourceUsage().maxRSS))`;
const ARMS = ["xax", "clang_wasi", "rustc_wasi", "null"];
const sha256 = data => crypto.createHash("sha256").update(data).digest("hex");
const median = values => [...values].sort((a, b) => a - b)[values.length >> 1];

const [modules, input, reference, evidence, rounds = "31", warmup = "2"] = process.argv.slice(2);
const expected = sha256(fs.readFileSync(reference)), empty = sha256(""), results = {}, order = [];
const output = path.join(os.tmpdir(), `wasi-jsonmin-${process.pid}.out`);
for (const name of ARMS) {
  const module = fs.readFileSync(path.join(modules, `${name}.wasm`));
  results[name] = { module_bytes: module.length, module_sha256: sha256(module), wall_seconds_samples: [], peak_working_set_kib: [] };
}
for (let round = 0; round < Number(warmup) + Number(rounds); round++) {
  for (let i = 0; i < ARMS.length; i++) {
    const name = ARMS[(round + i) % ARMS.length];
    const stdin = fs.openSync(input, "r"), stdout = fs.openSync(output, "w");
    const start = process.hrtime.bigint();
    const run = spawnSync(process.execPath, [...FLAGS, "-e", RUNNER, path.join(modules, `${name}.wasm`)], { stdio: [stdin, stdout, "pipe"] });
    const seconds = Number(process.hrtime.bigint() - start) / 1e9;
    fs.closeSync(stdin);
    fs.closeSync(stdout);
    if (run.status !== 0 || sha256(fs.readFileSync(output)) !== (name === "null" ? empty : expected)) throw new Error(`${name}, round ${round}: exit ${run.status}, ${run.stderr}`);
    if (round < Number(warmup)) continue;
    order.push(name);
    results[name].wall_seconds_samples.push(seconds);
    results[name].peak_working_set_kib.push(Number(run.stderr));
  }
}
fs.rmSync(output);
for (const name of ARMS) console.log(name, median(results[name].wall_seconds_samples), median(results[name].peak_working_set_kib), results[name].module_bytes);
fs.writeFileSync(evidence, JSON.stringify({ schema: "xax-wasi-jsonmin-evidence-v1", issue: "#299", role: "leadership", r4_device: os.hostname(),
  host: { os: `${os.version()} ${os.release()}`, cpu: os.cpus()[0].model.trim(), node: process.version },
  method: { rounds: Number(rounds), warmup: Number(warmup), flags: FLAGS, document_sha256: sha256(fs.readFileSync(input)), output_sha256: expected, order }, results }, null, 1) + "\n");

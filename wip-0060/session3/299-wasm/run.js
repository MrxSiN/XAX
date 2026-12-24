
const fs=require("fs");const {WASI}=require("node:wasi");
const bytes=fs.readFileSync(process.argv[2]);
if(!WebAssembly.validate(bytes)){console.error("INVALID");process.exit(99)}
const wasi=new WASI({version:"preview1",args:["p"],env:{},returnOnExit:true});
const i=new WebAssembly.Instance(new WebAssembly.Module(bytes),wasi.getImportObject());
process.exitCode=wasi.start(i);

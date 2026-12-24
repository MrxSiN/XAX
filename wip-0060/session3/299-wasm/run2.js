
const fs=require("fs");const {WASI}=require("node:wasi");
const bytes=fs.readFileSync(process.argv[2]);
if(!WebAssembly.validate(bytes)){console.error("INVALID");process.exit(99)}
const wasi=new WASI({version:"preview1",args:["p"],env:{},returnOnExit:true});
process.on("exit",()=>process.stderr.write("EXIT\n"));process.stderr.write("compiled\n");const i=new WebAssembly.Instance(new WebAssembly.Module(bytes),wasi.getImportObject());
process.stderr.write("start\n");process.exitCode=wasi.start(i);process.stderr.write("returned\n");

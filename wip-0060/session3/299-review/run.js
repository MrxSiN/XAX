const{WASI}=require('node:wasi'),fs=require('fs');const R=process.argv[2],n=+process.argv[3];
const m=new WebAssembly.Module(fs.readFileSync(R+'/jsonmin.wasm'));const rc=[];
for(let i=0;i<n;i++){const a=fs.openSync(`${R}/in/${i}`,'r'),b=fs.openSync(`${R}/out/${i}`,'w'),c=fs.openSync(`${R}/out/${i}.e`,'w');
let s;try{const w=new WASI({version:'preview1',args:['jsonmin'],returnOnExit:true,stdin:a,stdout:b,stderr:c});s=w.start(new WebAssembly.Instance(m,w.getImportObject()))}catch(e){s=String(e)}
rc.push(s);[a,b,c].forEach(fs.closeSync)}
fs.writeFileSync(R+'/rc',JSON.stringify(rc));

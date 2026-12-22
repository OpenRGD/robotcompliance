"use strict";
// Bounded local bridge to the platform's Ed25519 verifier. No private keys.
const fs=require("node:fs"),{createPublicKey,verify}=require("node:crypto");
function read(){
 const buf=Buffer.alloc(8193);let n=0;
 while(n<buf.length){const got=fs.readSync(0,buf,n,buf.length-n,null);if(!got)break;n+=got}
 if(n>8192)throw Error("INPUT_LIMIT");
 return JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(buf.subarray(0,n)));
}
try{
 const x=read();
 if(!x||typeof x!=="object"||Array.isArray(x)||Object.keys(x).sort().join("|")!=="message_hex|public_key_spki_hex|signature_hex")throw Error("INPUT_SHAPE");
 if(typeof x.public_key_spki_hex!=="string"||!/^302a300506032b6570032100[0-9a-f]{64}$/.test(x.public_key_spki_hex)
 ||typeof x.signature_hex!=="string"||!/^([0-9a-f]{2}){64}$/.test(x.signature_hex)
 ||typeof x.message_hex!=="string"||!/^(?:[0-9a-f]{2}){1,2048}$/.test(x.message_hex))throw Error("INPUT_ENCODING");
 const key=createPublicKey({key:Buffer.from(x.public_key_spki_hex,"hex"),format:"der",type:"spki"});
 if(key.asymmetricKeyType!=="ed25519")throw Error("KEY_TYPE");
 process.stdout.write(verify(null,Buffer.from(x.message_hex,"hex"),key,Buffer.from(x.signature_hex,"hex"))?"valid\n":"invalid\n");
}catch(e){console.error("ED25519_VERIFICATION_BACKEND_ERROR");process.exitCode=1}

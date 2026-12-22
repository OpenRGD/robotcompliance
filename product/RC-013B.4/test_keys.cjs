"use strict";
// TEST-ONLY PUBLICLY KNOWN SEEDS. Never use these keys as real trust anchors.
// No private key is exported or written to disk.
const fs=require("node:fs"),{createPrivateKey,createPublicKey,sign}=require("node:crypto");
const mode=process.argv[2];if(!["fixture-a","fixture-b"].includes(mode))throw Error("SYNTHETIC_KEY_SELECTOR_REQUIRED");
const seed=Buffer.alloc(32,mode==="fixture-a"?0x11:0x22);
const pkcs8=Buffer.concat([Buffer.from("302e020100300506032b657004220420","hex"),seed]);
const key=createPrivateKey({key:pkcs8,format:"der",type:"pkcs8"});
const public_key_spki_hex=createPublicKey(key).export({format:"der",type:"spki"}).toString("hex");
const message=fs.readFileSync(0);if(message.length>2048)throw Error("TEST_MESSAGE_LIMIT");
process.stdout.write(JSON.stringify({public_key_spki_hex,signature_hex:sign(null,message,key).toString("hex")})+"\n");

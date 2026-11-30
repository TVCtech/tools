"use strict";
const {test} = require("node:test"), assert = require("node:assert/strict");
const fs = require("node:fs"), path = require("node:path"), os = require("node:os");
const {build} = require("../scripts/build-staff.cjs"), {buildWheel} = require("../scripts/build-wheel.cjs");
const engine = require("staticrypt/lib/cryptoEngine.js"), codec = require("staticrypt/lib/codec.js").init(engine);
const root = path.resolve(__dirname, "..");
function fixture() {
    const base = fs.mkdtempSync(path.join(os.tmpdir(), "wheel-build-")), source = path.join(base,"wheel");
    fs.mkdirSync(path.join(source,"assets/calsis-wheel"),{recursive:true});
    fs.writeFileSync(path.join(source,"assets/calsis-wheel/fixture.webp"),"PRIVATE-PICTURE-FIXTURE");
    fs.writeFileSync(path.join(source,"calsis-systems-all.json"),JSON.stringify([
        {id:"160",name:"Public fixture",picture:"assets/calsis-wheel/calsis-160-button-v2.webp"},
        {id:"owned",name:"PRIVATE-ASSIGNED-FIXTURE",picture:"assets/calsis-wheel/fixture.webp"},
        {id:"excluded",name:"PRIVATE-EXCLUDED-FIXTURE",picture:null},
    ]));
    fs.writeFileSync(path.join(source,"calsis-systems-by-account.json"),JSON.stringify({note:"fixture",admin:["160","owned"],ss7:["owned","160"]}));
    return {base,source};
}
function data(html) { return JSON.parse(html.match(/<script id="calsis-systems" type="application\/json">([\s\S]*?)<\/script>/)[1]); }
async function decrypt(output,id,keys) {
    const config=JSON.parse(fs.readFileSync(path.join(output,id+".html"),"utf8").match(/<script id="staff-config" type="application\/json">(.*?)<\/script>/s)[1]);
    const key=keys.roles[id]||keys.accounts[id];const result=await codec.decode(config.encrypted.staticryptEncryptedMsgUniqueVariableName,key.hash,key.salt);assert(result.success);return JSON.parse(result.decoded);
}
test("wheel variants contain only assigned data and embedded pictures, in policy order",()=>{
    const f=fixture();try {
        const wheel=buildWheel({source:f.source,publicRoot:root});
        const tool=wheel.forAccount({id:"ss7",role:"technician"});
        assert.deepEqual(data(tool.html).map(s=>s.id),["owned","160"]);
        assert.equal(Buffer.from(data(tool.html)[0].picture.split(",")[1],"base64").toString(),"PRIVATE-PICTURE-FIXTURE");
        assert(!tool.html.includes("PRIVATE-EXCLUDED-FIXTURE"));
        assert(!tool.html.includes("assets/calsis-wheel/"));
        assert(tool.html.includes('hidden=""')&&tool.html.includes("display:none !important"));
        assert.equal(wheel.forAccount({id:"training",role:"technician"}),null);
        fs.writeFileSync(path.join(f.source,"calsis-systems-by-account.json"),JSON.stringify({admin:["unknown"]}));
        assert.throws(()=>buildWheel({source:f.source,publicRoot:root}),/policy/);
        assert.throws(()=>buildWheel({source:root,publicRoot:root}),/outside/);
    } finally {fs.rmSync(f.base,{recursive:true,force:true});}
});
test("encrypted wheel assignment survives ordinary rebuilds and role password changes",async()=>{
    const f=fixture();try {
        const source=path.join(f.base,"tools"),output=path.join(f.base,"site"),keyFile=path.join(f.base,"keys.json");
        fs.cpSync(path.join(root,"examples/staff"),source,{recursive:true});
        const args={source,output,keyFile};
        await build({...args,wheelSource:f.source,passwords:{admin:"fixture-admin-password",technician:"fixture-technician-password"},companyAccounts:[{id:"ss7",label:"SS7",password:"fixture-company-password"}]});
        let keys=JSON.parse(fs.readFileSync(keyFile));
        const before=await decrypt(output,"ss7",keys);
        assert.deepEqual(data(before.tools.find(t=>t.id==="calsis-wheel-spacer").html).map(s=>s.id),["owned","160"]);
        assert(!(await decrypt(output,"technician",keys)).tools.some(t=>t.id==="calsis-wheel-spacer"));
        assert(!fs.readFileSync(path.join(output,"ss7.html"),"utf8").includes("PRIVATE-ASSIGNED-FIXTURE"));
        await build(args);keys=JSON.parse(fs.readFileSync(keyFile));assert.deepEqual(await decrypt(output,"ss7",keys),before);
        await build({...args,passwords:{admin:"new-fixture-admin-password",technician:"new-fixture-technician-password"}});keys=JSON.parse(fs.readFileSync(keyFile));
        assert((await decrypt(output,"admin",keys)).tools.some(t=>t.id==="calsis-wheel-spacer"));
        assert.deepEqual(await decrypt(output,"ss7",keys),before);
    } finally {fs.rmSync(f.base,{recursive:true,force:true});}
});

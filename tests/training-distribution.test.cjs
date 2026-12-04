"use strict";
const {test}=require("node:test"), assert=require("node:assert/strict");
const fs=require("node:fs"),path=require("node:path"),os=require("node:os"),crypto=require("node:crypto");
const {build}=require("../scripts/build-staff.cjs"),{revision}=require("../scripts/training-distribution.cjs");
const engine=require("staticrypt/lib/cryptoEngine.js"),codec=require("staticrypt/lib/codec.js").init(engine);
const root=path.resolve(__dirname,"..");
async function account(site,id,keys){const page=fs.readFileSync(path.join(site,id+".html"),"utf8"),config=JSON.parse(page.match(/<script id="staff-config" type="application\/json">(.*?)<\/script>/s)[1]),key=keys.roles[id]||keys.accounts[id];const result=await codec.decode(config.encrypted.staticryptEncryptedMsgUniqueVariableName,key.hash,key.salt);assert(result.success);return JSON.parse(result.decoded);}
function decrypt(site,descriptor,key){const bytes=fs.readFileSync(path.join(site,descriptor.manifest)),cipher=crypto.createDecipheriv("aes-256-gcm",Buffer.from(key,"hex"),bytes.subarray(4,16));cipher.setAAD(Buffer.from(descriptor.id+":manifest"));cipher.setAuthTag(bytes.subarray(-16));return JSON.parse(Buffer.concat([cipher.update(bytes.subarray(16,-16)),cipher.final()]));}
test("release fingerprints ignore platform text line endings while preserving binary differences",()=>{
 const source=fs.mkdtempSync(path.join(os.tmpdir(),"release-line-endings-"));try{
  const file=path.join(source,"page.html");fs.writeFileSync(file,"<html>\nCourse\n</html>\n");const expected=revision(source);fs.writeFileSync(file,"<html>\r\nCourse\r\n</html>\r\n");assert.equal(revision(source),expected);
  const pdf=path.join(source,"manual.pdf");fs.writeFileSync(pdf,"%PDF-\r\nfixture");const before=revision(source);fs.writeFileSync(pdf,"%PDF-\nfixture");assert.notEqual(revision(source),before);
 }finally{fs.rmSync(source,{recursive:true,force:true});}
});
test("working training uses separate keys, only assigned reviewers, and keeps frozen ciphertext unchanged",async()=>{
 const base=fs.mkdtempSync(path.join(os.tmpdir(),"training-distribution-"));try{
  const tools=path.join(base,"tools"),site=path.join(base,"site"),keyFile=path.join(base,"keys.json"),distribution=path.join(base,"release.json"),configuration=path.join(base,"host.json");
  fs.cpSync(path.join(root,"examples/staff"),tools,{recursive:true});
  for(const edition of ["frozen","working"]){fs.mkdirSync(path.join(base,edition,"quiz"),{recursive:true});fs.writeFileSync(path.join(base,edition,"quiz/settings.json"),JSON.stringify({questionsPerTest:20}));fs.writeFileSync(path.join(base,edition,"index.html"),'<html><body>'+edition+'</body></html>');}
  fs.writeFileSync(distribution,JSON.stringify({version:1,frozen:{source:"frozen",revision:revision(path.join(base,"frozen"))},working:{source:"working",accounts:["admin","ss7senior"]}}));
  fs.writeFileSync(configuration,JSON.stringify({accounts:{admin:{company:null},technician:{company:null},ss7:{company:"SubSea7"},training:{company:null},ss7senior:{company:"SubSea7",recordingAccount:"ss7"}}}));
  const args={source:tools,output:site,keyFile,trainingDistribution:distribution,trainingConfigurationFile:configuration};
  await build({...args,passwords:{admin:"fixture-admin-password",technician:"fixture-technician-password"},companyAccounts:["ss7","training","ss7senior"].map(id=>({id,label:id,password:"fixture-"+id+"-password"}))});
  let keys=JSON.parse(fs.readFileSync(keyFile));const staff=(await account(site,"ss7",keys)).training,senior=(await account(site,"ss7senior",keys)).training;
  assert.equal(staff.id,"calsis-160");assert.equal(staff.edition,"frozen");assert.equal(senior.id,"calsis-160-working");assert.equal(senior.edition,"working");assert.equal(senior.company,staff.company);assert.equal(senior.recording.account,"ss7");assert.notEqual(staff.key,senior.key);
  assert.equal((await account(site,"admin",keys)).training.id,senior.id);assert.equal((await account(site,"training",keys)).training.id,staff.id);
  assert.throws(()=>decrypt(site,senior,staff.key));assert.equal(decrypt(site,senior,senior.key).id,senior.id);
  fs.writeFileSync(path.join(base,"working","review-only.json"),JSON.stringify({message:"PRIVATE-REVIEW-ONLY"}));
  await build({source:tools,output:site,keyFile});keys=JSON.parse(fs.readFileSync(keyFile));
  assert.deepEqual((await account(site,"ss7",keys)).training,staff);const updated=(await account(site,"ss7senior",keys)).training;
  assert.notEqual(updated.manifest,senior.manifest);assert.notEqual(updated.revision,senior.revision);
  assert(!decrypt(site,staff,staff.key).files["review-only.json"]);assert(decrypt(site,updated,updated.key).files["review-only.json"]);
  const oldPage=fs.readFileSync(path.join(site,"ss7.html"));fs.writeFileSync(path.join(base,"frozen","index.html"),"UNAPPROVED CHANGE");
  await assert.rejects(build({source:tools,output:site,keyFile}),/Frozen training changed/);assert.deepEqual(fs.readFileSync(path.join(site,"ss7.html")),oldPage);
  const release=JSON.parse(fs.readFileSync(distribution));release.frozen.revision=revision(path.join(base,"frozen"));fs.writeFileSync(distribution,JSON.stringify(release));
  await assert.rejects(build({source:tools,output:site,keyFile}),/Direct approval/);assert.deepEqual(fs.readFileSync(path.join(site,"ss7.html")),oldPage);
  await build({source:tools,output:site,keyFile,approvedTrainingRevision:release.frozen.revision});
  assert.equal(JSON.parse(fs.readFileSync(keyFile)).trainingFrozenRevision,release.frozen.revision);
 }finally{fs.rmSync(base,{recursive:true,force:true});}
});

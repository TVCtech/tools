"use strict";
const fs = require("node:fs"), path = require("node:path"), crypto = require("node:crypto");
const {buildTraining} = require("./build-training.cjs");
const sha = bytes => crypto.createHash("sha256").update(bytes).digest("hex");
const TEXT = new Set([".html",".css",".js",".json",".md",".cjs",".py",".txt",".svg",".yml",".yaml"]);
function revision(source) {
    const entries = [];
    function walk(directory) {
        for (const item of fs.readdirSync(directory, {withFileTypes:true})) {
            if (item.isSymbolicLink()) throw new Error("Training snapshots cannot contain symlinks.");
            const file = path.join(directory,item.name);
            if (item.isDirectory()) walk(file);
            else {
                const bytes=fs.readFileSync(file);
                const content=TEXT.has(path.extname(file))?Buffer.from(bytes.toString("latin1").replaceAll("\r\n","\n"),"latin1"):bytes;
                entries.push([path.relative(source,file).split(path.sep).join("/"),sha(content)]);
            }
        }
    }
    walk(source); entries.sort((a,b)=>a[0]<b[0]?-1:a[0]>b[0]?1:0);
    return sha(Buffer.from(JSON.stringify(entries)));
}
function buildDistribution({filename,output,keys,configuration,approvedRevision}) {
    filename = fs.realpathSync(filename);
    const root = path.dirname(filename), record = JSON.parse(fs.readFileSync(filename,"utf8"));
    if (record.version !== 1 || !Array.isArray(record.working?.accounts) || !record.working.accounts.includes("admin") || new Set(record.working.accounts).size !== record.working.accounts.length || record.working.accounts.some(id=>!/^[a-z][a-z0-9-]{1,39}$/.test(id))) throw new Error("Invalid training distribution.");
    if (record.working.accounts.slice().sort().join(",") !== "admin,ss7senior") throw new Error("Working training is restricted to Admin and SS7 Senior.");
    const sources = {};
    for (const edition of ["frozen","working"]) {
        if (typeof record[edition]?.source !== "string") throw new Error("Missing training edition source.");
        sources[edition] = fs.realpathSync(path.resolve(root,record[edition].source));
        if (!sources[edition].startsWith(root+path.sep)) throw new Error("Training editions must remain in the private training folder.");
    }
    if (sources.frozen===sources.working || sources.frozen.startsWith(sources.working+path.sep) || sources.working.startsWith(sources.frozen+path.sep)) throw new Error("Training editions need separate sibling sources.");
    const frozenRevision=revision(sources.frozen),workingRevision=revision(sources.working);
    if (record.frozen.revision!==frozenRevision) throw new Error("Frozen training changed without an approved promotion. Restore it or use the promotion script.");
    if (keys.trainingFrozenRevision && keys.trainingFrozenRevision!==frozenRevision && approvedRevision!==frozenRevision) throw new Error("Frozen release changed. Direct approval and the publisher's exact approved revision are required.");
    keys.trainingFrozenRevision=frozenRevision;
    if (!configuration?.accounts) throw new Error("Training distribution requires its private account configuration.");
    const reviewers=new Set(record.working.accounts), profiles=configuration.accounts;
    if (record.working.accounts.some(id=>!Object.hasOwn(profiles,id))) throw new Error("A review account is missing its training profile.");
    const packages={};
    for (const edition of ["frozen","working"]) {
        const accounts=Object.fromEntries(Object.entries(profiles).filter(([id])=>reviewers.has(id)===(edition==="working")));
        packages[edition]=buildTraining({source:sources[edition],output,keys,configuration:{...configuration,accounts},id:edition==="working"?"calsis-160-working":"calsis-160"});
    }
    return {filename,files:{...packages.frozen.files,...packages.working.files},forAccount(account) {
        const edition=reviewers.has(account.id)?"working":"frozen", descriptor=packages[edition].forAccount(account);
        return descriptor?{...descriptor,label:descriptor.label+(edition==="working"?" (Working review)":""),edition,revision:(edition==="working"?workingRevision:frozenRevision).slice(0,12)}:null;
    }};
}
module.exports={buildDistribution,revision};

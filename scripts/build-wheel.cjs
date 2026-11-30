"use strict";
const fs = require("node:fs"), path = require("node:path");
const {parse, serialize} = require("parse5");
const ID = "calsis-wheel-spacer";
const IMAGE_TYPES = {".png":"image/png", ".webp":"image/webp", ".jpg":"image/jpeg", ".svg":"image/svg+xml"};
function inside(root, target) { return target === root || target.startsWith(root + path.sep); }

function buildWheel({source, publicRoot}) {
    source = fs.realpathSync(source); publicRoot = fs.realpathSync(publicRoot);
    if (inside(publicRoot, source)) throw new Error("Private wheel source must stay outside the public repository.");
    const systems = JSON.parse(fs.readFileSync(path.join(source, "calsis-systems-all.json"), "utf8"));
    const policies = JSON.parse(fs.readFileSync(path.join(source, "calsis-systems-by-account.json"), "utf8"));
    if (!Array.isArray(systems) || !systems.length || new Set(systems.map(s => s.id)).size !== systems.length) throw new Error("Invalid wheel systems catalogue.");
    const catalogue = new Map(systems.map(system => [system.id, system]));
    for (const [account, ids] of Object.entries(policies)) {
        if (account === "note") continue;
        if (!/^[a-z][a-z0-9-]{1,39}$/.test(account) || !Array.isArray(ids) || !ids.length || new Set(ids).size !== ids.length || ids.some(id => !catalogue.has(id))) throw new Error("Invalid wheel account policy.");
    }
    const template = fs.readFileSync(path.join(publicRoot, "Calsis160WheelSpacerCalc.html"), "utf8");
    function image(reference) {
        if (typeof reference !== "string" || !/^assets\/calsis-wheel\/[a-zA-Z0-9_.-]+$/.test(reference)) throw new Error("Invalid private calculator picture path.");
        const type = IMAGE_TYPES[path.extname(reference)];
        if (!type) throw new Error("Unsupported calculator picture type.");
        const base = fs.existsSync(path.join(source, reference)) ? source : publicRoot;
        const filename = fs.realpathSync(path.join(base, reference));
        if (!inside(base, filename)) throw new Error("Calculator pictures cannot leave their source folder.");
        return "data:" + type + ";base64," + fs.readFileSync(filename).toString("base64");
    }
    return {
        source,
        forAccount(account) {
            if (!Object.hasOwn(policies, account.id)) return null;
            const selected = policies[account.id].map(id => {
                const system = {...catalogue.get(id)};
                if (system.picture) system.picture = image(system.picture);
                return system;
            });
            const document = parse(template);
            let blocks = 0, backButtons = 0;
            function walk(node) {
                const attr = name => node.attrs?.find(a => a.name === name)?.value;
                if (node.tagName === "script" && attr("id") === "calsis-systems") {
                    blocks++;
                    if (attr("type") !== "application/json") throw new Error("Wheel data must be JSON.");
                    const publicSystems = JSON.parse(node.childNodes.map(n => n.value || "").join(""));
                    if (publicSystems.length !== 1 || publicSystems[0].id !== "160") throw new Error("Public calculator must contain only the 160.");
                    node.childNodes = [{nodeName:"#text", value:JSON.stringify(selected).replaceAll("<", "\\u003c"), parentNode:node}];
                }
                if (node.tagName === "a" && (attr("class") || "").split(/\s+/).includes("back-button")) {
                    backButtons++;
                    node.attrs.push({name:"hidden", value:""});
                    node.attrs.push({name:"style", value:"display:none !important"});
                }
                for (const attribute of node.attrs || []) {
                    if (["src", "href", "xlink:href"].includes(attribute.name) && attribute.value.startsWith("assets/calsis-wheel/")) attribute.value = image(attribute.value);
                }
                for (const child of node.childNodes || []) walk(child);
            }
            walk(document);
            if (blocks !== 1 || backButtons !== 1) throw new Error("Calculator needs exactly one systems block and back button.");
            // Runtime-created SVG/image paths are also embedded so opaque frames need no asset requests.
            const html = serialize(document).replace(/(["'])(assets\/calsis-wheel\/[a-zA-Z0-9_.-]+\.(?:png|webp|jpg|svg))\1/g, (_, quote, reference) => quote + image(reference) + quote);
            return {id:ID, title:"CALSIS Wheel Spacer Calculator", access:account.role, html};
        },
    };
}
module.exports = {buildWheel, ID};

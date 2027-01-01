"""sw.js 를 실제로 돌려 봄 (네트워크 없이 node vm): 인터넷이 매달리면 담아 둔 것으로 열리는지.

시계는 가짜 — 기다리는 시간만큼 실제로 쉬지 않음.
"""
from pathlib import Path
import subprocess

js = r"""
const fs = require("fs"), vm = require("vm"), assert = require("assert");
function load(net, hits) {
  const on = {}, puts = [], waits = [];
  const ctx = { URL, Promise, Date, console, Request: class {}, Response: { error: () => "ERR" },
    setTimeout: (f, ms) => { waits.push(ms); return setImmediate(f); }, clearTimeout: clearImmediate,
    fetch: net, caches: { match: async (r) => hits[typeof r === "string" ? r : r.url], open: async () => ({ put: (r) => puts.push(r.url) }) },
    self: { location: { origin: "https://h" }, addEventListener: (n, f) => { on[n] = f; } } };
  vm.runInNewContext(fs.readFileSync("sw.js", "utf8"), ctx);
  const get = (path, mode = "no-cors") => { let out; const url = "https://h" + path;
    on.fetch({ request: { url, method: "GET", mode, headers: { has: () => false } }, waitUntil() {}, respondWith: (p) => { out = p; } }); return out; };
  return { get, puts, waits };
}
const ok = () => ({ ok: true, type: "basic", clone: () => "copy" });
const hang = () => new Promise(() => {});
(async () => {
  let w = load(async () => ok(), { "https://h/app.js": "old" });
  assert.equal((await w.get("/app.js")).ok, true); await 0; await 0; assert.deepEqual(w.puts, ["https://h/app.js"]);   // 잘 되면 새 것 + 담기
  w = load(hang, { "https://h/": "page", "https://h/app.js": "old" });
  assert.equal(await w.get("/", "navigate"), "page"); assert.equal(await w.get("/app.js"), "old");   // 매달리면 담아 둔 것
  assert(w.waits[0] >= 1000 && w.waits[0] <= 5000); assert.equal(w.waits[1], 0);   // 두 번째 파일부터는 안 기다림
  w = load(async () => { throw new Error("down"); }, { "./index.html": "shell" });
  assert.equal(await w.get("/x", "navigate"), "shell"); assert.equal(await w.get("/app.js"), "ERR");
  let go; w = load(() => new Promise((r) => { go = r; }), {});
  const p = w.get("/app.js"); setTimeout(() => go(ok()), 30); assert.equal((await p).ok, true);   // 담아 둔 것이 없으면 끝까지 기다림
  assert.equal(w.get("/api/tracks"), undefined);   // 자료는 안 맡음
  console.log("sw 기다림 검사 통과"); process.exit(0);
})().catch((e) => { console.error(e); process.exit(1); });
"""
subprocess.run(["node", "-e", js], check=True, cwd=Path(__file__).resolve().parent.parent)

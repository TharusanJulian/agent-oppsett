import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";

import { findLargeDeletions, parseAllowList, parseNumstatZ } from "./diff-guard.mjs";

const script = new URL("./diff-guard.mjs", import.meta.url).pathname;

// Git exports GIT_DIR, GIT_INDEX_FILE and friends to hooks. A child git process that inherited them would operate on
// the real repository instead of the temporary one, so every child gets a clean environment.
const cleanEnv = (extra = {}) => {
  const env = { ...process.env, ...extra };
  for (const key of Object.keys(env)) if (key.startsWith("GIT_")) delete env[key];
  return env;
};

// Create an isolated repository and prove that git really operates on it before anything is written.
function createRepository() {
  const dir = realpathSync(mkdtempSync(join(tmpdir(), "diff-guard-")));
  const git = (...args) =>
    execFileSync("git", ["-c", "user.name=Test", "-c", "user.email=test@example.com", ...args], {
      cwd: dir,
      env: cleanEnv(),
      stdio: "pipe",
    });
  git("init", "-q");
  const top = realpathSync(git("rev-parse", "--show-toplevel").toString().trim());
  assert.equal(top, dir, "the test repository must be the temporary directory, never the real repository");
  return { dir, git };
}

const sizes = (map) => (path) => map[path] ?? 0;

test("parses plain, binary and renamed numstat records", () => {
  const nul = "\u0000";
  const output = ["1\t95\tdocs/A.md", "-\t-\timage.png", "120\t3\t", "old/name.ts", "new/name.ts", ""].join(nul);
  assert.deepEqual(parseNumstatZ(output), [
    { path: "docs/A.md", added: 1, deleted: 95 },
    { path: "new/name.ts", renamedFrom: "old/name.ts", added: 120, deleted: 3 },
  ]);
});

test("flags a file that keeps almost none of its lines", () => {
  const files = [{ path: "docs/DEPLOYMENT.md", added: 1, deleted: 95 }];
  const result = findLargeDeletions({ files, oldLines: sizes({ "docs/DEPLOYMENT.md": 96 }) });
  assert.equal(result.length, 1);
  assert.match(result[0], /docs\/DEPLOYMENT\.md: 95 of 96 lines removed \(99%\)/);
});

test("allows ordinary edits, small deletions and growth", () => {
  const files = [
    { path: "a.ts", added: 40, deleted: 29 },
    { path: "b.ts", added: 10, deleted: 40 },
    { path: "c.md", added: 5, deleted: 3 },
  ];
  const oldLines = sizes({ "a.ts": 40, "b.ts": 200, "c.md": 60 });
  assert.deepEqual(findLargeDeletions({ files, oldLines }), []);
});

test("measures a rename against the file's old path and ignores lockfiles", () => {
  const moved = [{ path: "new.ts", renamedFrom: "old.ts", added: 150, deleted: 2 }];
  assert.deepEqual(findLargeDeletions({ files: moved, oldLines: sizes({ "old.ts": 150 }) }), []);
  const lock = [{ path: "pnpm-lock.yaml", added: 10, deleted: 900 }];
  assert.deepEqual(findLargeDeletions({ files: lock, oldLines: sizes({ "pnpm-lock.yaml": 1000 }) }), []);
});

test("flags outright deletion of a core document, even a short one", () => {
  const files = [{ path: "README.md", added: 0, deleted: 12 }];
  assert.match(findLargeDeletions({ files, oldLines: sizes({ "README.md": 12 }) })[0], /core document deleted/);
  const other = [{ path: "docs/old-note.md", added: 0, deleted: 12 }];
  assert.deepEqual(findLargeDeletions({ files: other, oldLines: sizes({ "docs/old-note.md": 12 }) }), []);
});

test("an explicit acknowledgement allows an intentional deletion", () => {
  const files = [{ path: "apps/api/big.py", added: 5, deleted: 400 }];
  const oldLines = sizes({ "apps/api/big.py": 420 });
  assert.equal(findLargeDeletions({ files, oldLines }).length, 1);
  const allow = parseAllowList({ allowEnv: "x.md", prBody: "Notes\nAllow-large-deletion: apps/api/big.py\nmore" });
  assert.deepEqual(allow, ["x.md", "apps/api/big.py"]);
  assert.deepEqual(findLargeDeletions({ files, oldLines, allow }), []);
});

test("blocks a truncated file in a real repository and accepts an acknowledged one", () => {
  const { dir, git } = createRepository();
  try {
    mkdirSync(join(dir, "docs"));
    writeFileSync(join(dir, "docs/DEPLOYMENT.md"), Array.from({ length: 96 }, (_, i) => `line ${i}\n`).join(""));
    git("add", "-A");
    git("commit", "-q", "-m", "initial");

    writeFileSync(join(dir, "docs/DEPLOYMENT.md"), "\n");
    git("add", "-A");
    const blocked = spawnSync("node", [script, "--staged"], { cwd: dir, encoding: "utf8", env: cleanEnv() });
    assert.equal(blocked.status, 1);
    assert.match(blocked.stderr, /docs\/DEPLOYMENT\.md: 9[56] of 96 lines removed/);
    assert.match(blocked.stderr, /Allow-large-deletion/);

    const allowed = spawnSync("node", [script, "--staged"], {
      cwd: dir,
      encoding: "utf8",
      env: cleanEnv({ DIFF_GUARD_ALLOW: "docs/DEPLOYMENT.md" }),
    });
    assert.equal(allowed.status, 0);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("passes a normal staged change and skips cleanly without a base commit", () => {
  const { dir, git } = createRepository();
  try {
    writeFileSync(join(dir, "a.md"), "one\ntwo\n");
    git("add", "-A");
    git("commit", "-q", "-m", "initial");
    writeFileSync(join(dir, "a.md"), "one\ntwo\nthree\n");
    git("add", "-A");
    assert.equal(spawnSync("node", [script, "--staged"], { cwd: dir, env: cleanEnv() }).status, 0);
    const env = cleanEnv({ BASE_SHA: "" });
    assert.equal(spawnSync("node", [script], { cwd: dir, env }).status, 0);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("hook-style GIT_* variables cannot redirect the test repository onto another repository", () => {
  const decoy = realpathSync(mkdtempSync(join(tmpdir(), "diff-guard-decoy-")));
  execFileSync("git", ["init", "-q"], { cwd: decoy, env: cleanEnv(), stdio: "pipe" });
  const saved = { GIT_DIR: process.env.GIT_DIR, GIT_INDEX_FILE: process.env.GIT_INDEX_FILE };
  process.env.GIT_DIR = join(decoy, ".git");
  process.env.GIT_INDEX_FILE = join(decoy, ".git", "index");
  let repository;
  try {
    repository = createRepository();
    writeFileSync(join(repository.dir, "x.md"), "x\n");
    repository.git("add", "-A");
    repository.git("commit", "-q", "-m", "inside the temporary repository");
    const decoyHead = spawnSync("git", ["rev-parse", "--verify", "HEAD"], { cwd: decoy, env: cleanEnv() });
    assert.notEqual(decoyHead.status, 0, "the decoy repository must stay untouched");
  } finally {
    for (const [key, value] of Object.entries(saved)) {
      if (value === undefined) delete process.env[key];
      else process.env[key] = value;
    }
    if (repository) rmSync(repository.dir, { recursive: true, force: true });
    rmSync(decoy, { recursive: true, force: true });
  }
});

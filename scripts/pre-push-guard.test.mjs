import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { dirname, resolve } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const repoRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const hookPath = resolve(repoRoot, ".githooks/pre-push");
const sha = "a".repeat(40);

function runHook(remoteRef) {
  return spawnSync(
    "sh",
    [hookPath, "origin", "https://example.invalid/example.git"],
    {
      encoding: "utf8",
      input: `refs/heads/feature/demo ${sha} ${remoteRef} ${sha}\n`,
    },
  );
}

for (const releaseRef of ["refs/heads/main", "refs/heads/master"]) {
  test(`rejects a feature push whose remote destination is ${releaseRef}`, () => {
    const result = runHook(releaseRef);
    assert.notEqual(result.status, 0);
    assert.match(result.stderr, /blocked/i);
    assert.match(result.stderr, /branch and PR/i);
  });
}

for (const allowedRef of ["refs/heads/staging", "refs/heads/feature/another"]) {
  test(`allows a push whose remote destination is ${allowedRef}`, () => {
    const result = runHook(allowedRef);
    assert.equal(result.status, 0, result.stderr);
  });
}

import { execFileSync } from "node:child_process";
import { pathToFileURL } from "node:url";

// Guards against a change that silently removes most of an existing file, as once happened to a deployment guide.
const minDeletedLines = 30;
const maxDeletedShare = 0.5;
const exemptFile = /(^|\/)(pnpm-lock\.yaml|uv\.lock|package-lock\.json|\.terraform\.lock\.hcl)$/;
const coreDocument = /^(README\.md|AGENTS\.md|CLAUDE\.md|docs\/(ARCHITECTURE|DATA_MODEL|DEPLOYMENT|PRODUCT|ROADMAP)\.md)$/;

/** Parse `git diff --numstat -z -M`. Renames arrive as `added\tdeleted\t\0old\0new\0`. */
export function parseNumstatZ(output) {
  const parts = output.split("\0");
  const files = [];
  for (let i = 0; i < parts.length; i += 1) {
    const match = parts[i].match(/^(\d+|-)\t(\d+|-)\t(.*)$/s);
    if (!match) continue;
    const [, added, deleted, path] = match;
    if (added === "-") continue; // binary file
    if (path === "") {
      files.push({ path: parts[i + 2], renamedFrom: parts[i + 1], added: Number(added), deleted: Number(deleted) });
      i += 2;
    } else {
      files.push({ path, added: Number(added), deleted: Number(deleted) });
    }
  }
  return files;
}

/**
 * `files` carry numstat counts; `oldLines(path)` returns the line count before the change.
 * Returns human-readable violations for files that lost at least half their lines or a core document that was deleted.
 */
export function findLargeDeletions({ files, oldLines, allow = [] }) {
  const violations = [];
  for (const file of files) {
    if (exemptFile.test(file.path) || allow.includes(file.path)) continue;
    if (file.deleted < minDeletedLines && !(coreDocument.test(file.path) && file.added === 0)) continue;
    const before = oldLines(file.renamedFrom ?? file.path);
    if (before === 0) continue;
    const share = file.deleted / before;
    const deletedOutright = file.added === 0 && file.deleted >= before;
    if (coreDocument.test(file.path) && deletedOutright) {
      violations.push(`${file.path}: core document deleted (${before} lines)`);
    } else if (file.deleted >= minDeletedLines && share >= maxDeletedShare) {
      violations.push(`${file.path}: ${file.deleted} of ${before} lines removed (${Math.round(share * 100)}%)`);
    }
  }
  return violations;
}

export function parseAllowList({ allowEnv = "", prBody = "" }) {
  const fromEnv = allowEnv.split(",").map((value) => value.trim()).filter(Boolean);
  const fromBody = [...prBody.matchAll(/^Allow-large-deletion:\s*(\S+)/gm)].map((match) => match[1]);
  return [...fromEnv, ...fromBody];
}

function git(args) {
  return execFileSync("git", args, { encoding: "utf8", maxBuffer: 64 * 1024 * 1024 });
}

function run() {
  const staged = process.argv.includes("--staged");
  const base = staged ? "HEAD" : process.env.BASE_SHA;
  if (!base) {
    console.log("No base commit; skipping the large-deletion guard.");
    return 0;
  }
  const diffArgs = staged ? ["diff", "--cached"] : ["diff"];
  const range = staged ? [] : [base, "HEAD"];
  const files = parseNumstatZ(git([...diffArgs, "--numstat", "-z", "-M", ...range]));
  const oldLines = (path) => {
    try {
      return git(["show", `${base}:${path}`]).split("\n").length - 1;
    } catch {
      return 0; // a new file has no earlier version
    }
  };
  const allow = parseAllowList({ allowEnv: process.env.DIFF_GUARD_ALLOW, prBody: process.env.PR_BODY });
  const violations = findLargeDeletions({ files, oldLines, allow });
  if (violations.length === 0) {
    console.log("Large-deletion guard: no file lost most of its content.");
    return 0;
  }
  console.error("Large-deletion guard failed. These changes remove most of an existing file:");
  for (const violation of violations) console.error(`  - ${violation}`);
  console.error(
    "If this is intentional, add a line `Allow-large-deletion: <path>` to the PR description (CI) " +
      "or set DIFF_GUARD_ALLOW=<path> for a local commit.",
  );
  return 1;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    process.exitCode = run();
  } catch (error) {
    // A guard that cannot run must not pass silently.
    console.error(`Large-deletion guard could not run: ${error.message}`);
    process.exitCode = 1;
  }
}

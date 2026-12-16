#!/usr/bin/env node
// Additive-only registrar for the T3 Code provider "iiiChatgpt".
// Pure Node.js built-ins; no external dependencies. Never prints settings content.

import {
  chmodSync,
  closeSync,
  constants,
  fchmodSync,
  fsyncSync,
  lstatSync,
  mkdirSync,
  openSync,
  readFileSync,
  readdirSync,
  renameSync,
  rmSync,
  symlinkSync,
  unlinkSync,
  writeFileSync,
  writeSync,
} from "node:fs";
import { randomBytes } from "node:crypto";
import { homedir, tmpdir } from "node:os";
import { basename, dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { isDeepStrictEqual } from "node:util";

export const INSTANCE_ID = "iiiChatgpt";
export const DISPLAY_NAME = "iii (ChatGPT)";

const DEFAULT_LAUNCHER_PATH = fileURLToPath(new URL("./iii-acp-launcher.sh", import.meta.url));

class ProviderError extends Error {
  constructor(message) {
    super(message);
    this.name = "ProviderError";
    this.safe = true;
  }
}

function isPlainObject(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function hasOwn(obj, key) {
  return Object.prototype.hasOwnProperty.call(obj, key);
}

export function desiredEntry(commandPath) {
  return {
    driver: "acpRegistry",
    displayName: DISPLAY_NAME,
    enabled: true,
    config: {
      enabled: true,
      source: "local",
      agentId: "",
      commandPath,
      commandArgs: [],
      customModels: [],
    },
  };
}

export function stagedEntry(commandPath) {
  return {
    driver: "acpRegistry",
    displayName: DISPLAY_NAME,
    enabled: false,
    config: {
      enabled: false,
      source: "local",
      agentId: "",
      commandPath,
      commandArgs: [],
      customModels: [],
    },
  };
}

function readSettingsRaw(settingsPath) {
  let st;
  try {
    st = lstatSync(settingsPath);
  } catch (err) {
    if (err && err.code === "ENOENT") {
      return { exists: false, bytes: null };
    }
    throw new ProviderError("cannot stat settings file (" + ((err && err.code) || "unknown") + ")");
  }
  if (st.isSymbolicLink()) {
    throw new ProviderError("refusing symlinked settings file");
  }
  if (!st.isFile()) {
    throw new ProviderError("settings path is not a regular file");
  }
  let fd;
  try {
    const flags = constants.O_RDONLY | (constants.O_NOFOLLOW || 0);
    fd = openSync(settingsPath, flags);
    return { exists: true, bytes: readFileSync(fd) };
  } catch (err) {
    if (err && err.code === "ELOOP") {
      throw new ProviderError("refusing symlinked settings file");
    }
    throw new ProviderError("cannot read settings file (" + ((err && err.code) || "unknown") + ")");
  } finally {
    if (fd !== undefined) {
      try {
        closeSync(fd);
      } catch {
        // ignore close failure
      }
    }
  }
}

function parseSettings(raw) {
  if (!raw.exists) {
    return {};
  }
  let data;
  try {
    data = JSON.parse(raw.bytes.toString("utf8"));
  } catch {
    throw new ProviderError("settings file is not valid JSON");
  }
  if (!isPlainObject(data)) {
    throw new ProviderError("settings file root must be an object");
  }
  if (hasOwn(data, "providerInstances") && !isPlainObject(data.providerInstances)) {
    throw new ProviderError("providerInstances must be an object");
  }
  return data;
}

function verifyLauncher(launcherPath) {
  let st;
  try {
    st = lstatSync(launcherPath);
  } catch (err) {
    if (err && err.code === "ENOENT") {
      throw new ProviderError("iii-acp launcher not found");
    }
    throw new ProviderError("cannot stat iii-acp launcher (" + ((err && err.code) || "unknown") + ")");
  }
  if (st.isSymbolicLink()) {
    throw new ProviderError("refusing symlinked iii-acp launcher");
  }
  if (!st.isFile()) {
    throw new ProviderError("iii-acp launcher is not a regular file");
  }
  if ((st.mode & 0o111) === 0) {
    throw new ProviderError("iii-acp launcher is not executable");
  }
}

function writeAll(fd, bytes) {
  let offset = 0;
  while (offset < bytes.length) {
    const written = writeSync(fd, bytes, offset, bytes.length - offset);
    if (written <= 0) {
      throw new ProviderError("short write while saving settings");
    }
    offset += written;
  }
}

function writeExclusive(path, bytes) {
  let fd;
  try {
    fd = openSync(path, "wx", 0o600);
    fchmodSync(fd, 0o600);
    writeAll(fd, bytes);
    fsyncSync(fd);
  } catch (err) {
    if (err instanceof ProviderError) {
      throw err;
    }
    throw new ProviderError("cannot write private file (" + ((err && err.code) || "unknown") + ")");
  } finally {
    if (fd !== undefined) {
      try {
        closeSync(fd);
      } catch {
        // ignore close failure
      }
    }
  }
  chmodSync(path, 0o600);
}

function createBackup(dir, base, bytes) {
  const stamp = new Date().toISOString().replace(/[:.]/g, "-");
  for (let attempt = 0; attempt < 50; attempt += 1) {
    const suffix = attempt === 0 ? stamp : stamp + "-" + attempt;
    const candidate = join(dir, base + ".bak." + suffix);
    let fd;
    try {
      fd = openSync(candidate, "wx", 0o600);
    } catch (err) {
      if (err && err.code === "EEXIST") {
        continue;
      }
      throw new ProviderError("cannot create backup file (" + ((err && err.code) || "unknown") + ")");
    }
    try {
      fchmodSync(fd, 0o600);
      writeAll(fd, bytes);
      fsyncSync(fd);
      closeSync(fd);
      fd = undefined;
      chmodSync(candidate, 0o600);
      return candidate;
    } catch (err) {
      if (fd !== undefined) {
        try {
          closeSync(fd);
        } catch {
          // ignore close failure
        }
      }
      try {
        unlinkSync(candidate);
      } catch {
        // ignore cleanup failure
      }
      if (err instanceof ProviderError) {
        throw err;
      }
      throw new ProviderError("cannot create backup file (" + ((err && err.code) || "unknown") + ")");
    }
  }
  throw new ProviderError("cannot allocate unique backup file");
}

function fsyncDirectoryBestEffort(dir) {
  let fd;
  try {
    fd = openSync(dir, constants.O_RDONLY);
    fsyncSync(fd);
  } catch {
    // best effort
  } finally {
    if (fd !== undefined) {
      try {
        closeSync(fd);
      } catch {
        // ignore
      }
    }
  }
}

function writeSettingsWithBackup({ settingsPath, originalRaw, nextData, onBeforeRename }) {
  const dir = dirname(settingsPath);
  const base = basename(settingsPath);
  try {
    mkdirSync(dir, { recursive: true, mode: 0o700 });
  } catch (err) {
    throw new ProviderError("cannot prepare settings directory (" + ((err && err.code) || "unknown") + ")");
  }

  const nextBytes = Buffer.from(JSON.stringify(nextData, null, 2) + "\n", "utf8");

  let backupPath = null;
  if (originalRaw.exists) {
    backupPath = createBackup(dir, base, originalRaw.bytes);
  }

  const tmpPath = join(dir, "." + base + ".tmp-" + process.pid + "-" + randomBytes(6).toString("hex"));
  let renamed = false;
  try {
    writeExclusive(tmpPath, nextBytes);
    if (typeof onBeforeRename === "function") {
      onBeforeRename();
    }
    const current = readSettingsRaw(settingsPath);
    const same =
      current.exists === originalRaw.exists &&
      (!current.exists || current.bytes.equals(originalRaw.bytes));
    if (!same) {
      throw new ProviderError("settings file changed during update; refusing to overwrite");
    }
    renameSync(tmpPath, settingsPath);
    renamed = true;
    chmodSync(settingsPath, 0o600);
    fsyncDirectoryBestEffort(dir);
    return backupPath;
  } catch (err) {
    if (err instanceof ProviderError) {
      throw err;
    }
    throw new ProviderError("cannot update settings file (" + ((err && err.code) || "unknown") + ")");
  } finally {
    if (!renamed) {
      try {
        unlinkSync(tmpPath);
      } catch {
        // already gone or never created
      }
    }
  }
}

function applyMode(data, mode, commandPath) {
  const desired = desiredEntry(commandPath);
  const staged = stagedEntry(commandPath);

  if (!hasOwn(data, "providerInstances")) {
    data.providerInstances = {};
  }
  const pi = data.providerInstances;
  const hasExisting = hasOwn(pi, INSTANCE_ID);
  const existing = hasExisting ? pi[INSTANCE_ID] : undefined;

  if (!hasExisting) {
    pi[INSTANCE_ID] = mode === "stage" ? staged : desired;
    return true;
  }

  const isDesired = isDeepStrictEqual(existing, desired);
  const isStaged = isDeepStrictEqual(existing, staged);

  if (isDesired) {
    return false;
  }
  if (isStaged) {
    if (mode === "stage") {
      return false;
    }
    pi[INSTANCE_ID] = desired;
    return true;
  }
  throw new ProviderError(INSTANCE_ID + " already exists with a conflicting configuration; refusing to overwrite");
}

function removeMode(data) {
  if (!hasOwn(data, "providerInstances")) {
    return false;
  }
  const pi = data.providerInstances;
  if (!hasOwn(pi, INSTANCE_ID)) {
    return false;
  }
  delete pi[INSTANCE_ID];
  return true;
}

export function runProviderRegistration({
  mode = "dry-run",
  settingsPath,
  launcherPath = DEFAULT_LAUNCHER_PATH,
  onBeforeRename,
} = {}) {
  if (!["dry-run", "stage", "apply", "remove"].includes(mode)) {
    throw new ProviderError("unknown mode");
  }
  if (typeof settingsPath !== "string" || settingsPath.length === 0) {
    throw new ProviderError("settings path is required");
  }

  if (mode === "stage" || mode === "apply") {
    verifyLauncher(launcherPath);
  }

  const effectiveSettingsPath = resolve(settingsPath);
  const originalRaw = readSettingsRaw(effectiveSettingsPath);
  const data = parseSettings(originalRaw);

  let changed;
  if (mode === "remove") {
    changed = removeMode(data);
  } else {
    changed = applyMode(data, mode, launcherPath);
  }

  if (mode === "dry-run") {
    return {
      ok: true,
      mode: "dry-run",
      action: "apply",
      instanceId: INSTANCE_ID,
      changed,
      backupPath: null,
    };
  }

  if (!changed) {
    return { ok: true, instanceId: INSTANCE_ID, backupPath: null, changed: false };
  }

  const backupPath = writeSettingsWithBackup({
    settingsPath: effectiveSettingsPath,
    originalRaw,
    nextData: data,
    onBeforeRename,
  });

  return { ok: true, instanceId: INSTANCE_ID, backupPath, changed: true };
}

function parseCliArgs(argv) {
  const modes = [];
  let settingsPath = join(homedir(), ".t3", "userdata", "settings.json");
  let launcherPath = DEFAULT_LAUNCHER_PATH;
  let help = false;

  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "--dry-run" || arg === "--stage" || arg === "--apply" || arg === "--remove") {
      modes.push(arg.slice(2));
    } else if (arg === "--selfcheck") {
      return { selfcheck: true };
    } else if (arg === "--help" || arg === "-h") {
      help = true;
    } else if (arg === "--settings-path") {
      const value = argv[i + 1];
      if (!value) {
        throw new ProviderError("--settings-path requires a value");
      }
      settingsPath = value;
      i += 1;
    } else if (arg === "--launcher-path") {
      const value = argv[i + 1];
      if (!value) {
        throw new ProviderError("--launcher-path requires a value");
      }
      launcherPath = value;
      i += 1;
    } else {
      throw new ProviderError("unknown argument");
    }
  }

  if (help) {
    return { help: true };
  }
  if (modes.length > 1) {
    throw new ProviderError("choose only one mode flag");
  }
  return { mode: modes.length === 1 ? modes[0] : "dry-run", settingsPath, launcherPath };
}

function usage() {
  return [
    "Usage: register-t3-provider.mjs [--dry-run] [--stage] [--apply] [--remove] [--selfcheck]",
    "                                 [--settings-path <path>]",
    "",
    "  --dry-run   Preview an additive registration of providerInstances.iiiChatgpt (default).",
    "  --stage     Register iiiChatgpt disabled until consent (exact acpRegistry local entry).",
    "  --apply     Enable the exact matching staged entry, or add the enabled entry.",
    "  --remove    Remove only providerInstances.iiiChatgpt.",
    "  --selfcheck Run offline contract checks in a temporary directory.",
    "",
    "Never prints settings content or existing provider entries.",
  ].join("\n");
}

function selfcheck() {
  const root = join(tmpdir(), "iii-t3-register-selfcheck-" + process.pid + "-" + randomBytes(6).toString("hex"));
  mkdirSync(root, { recursive: true, mode: 0o700 });
  let checks = 0;
  const assert = (cond, message) => {
    if (!cond) {
      throw new Error("selfcheck failed: " + message);
    }
    checks += 1;
  };
  const expectThrow = (fn, pattern, message) => {
    let threw = false;
    try {
      fn();
    } catch (err) {
      threw = true;
      if (pattern && !pattern.test(String(err && err.message))) {
        throw new Error("selfcheck failed: " + message + " (unexpected error)");
      }
    }
    assert(threw, message);
  };

  try {
    const launcher = join(root, "fake-launcher.sh");
    writeFileSync(launcher, "#!/bin/sh\nexit 0\n", { mode: 0o755 });
    chmodSync(launcher, 0o755);

    const settings = join(root, "settings.json");
    const original = {
      theme: "dark",
      providerInstances: {
        alpha: {
          driver: "acpRegistry",
          displayName: "Alpha",
          enabled: true,
          config: {
            enabled: true,
            source: "local",
            agentId: "",
            commandPath: "/bin/alpha",
            commandArgs: ["--x"],
            customModels: [{ id: "a" }],
          },
        },
        beta: { driver: "claude", weird: [1, 2, { nested: null }], unicode: "ok" },
      },
      other: { number: 42, bool: false },
    };
    const originalBytes = Buffer.from(JSON.stringify(original, null, 2) + "\n", "utf8");
    writeFileSync(settings, originalBytes, { mode: 0o600 });

    const dry = runProviderRegistration({ mode: "dry-run", settingsPath: settings, launcherPath: launcher });
    assert(dry.ok === true && dry.changed === true, "dry-run reports would-change");
    assert(dry.backupPath === null, "dry-run creates no backup");
    assert(readFileSync(settings).equals(originalBytes), "dry-run leaves settings untouched");
    assert(
      !readdirSync(root).some((name) => name.includes(".bak.")),
      "dry-run creates no backup file",
    );

    const stage1 = runProviderRegistration({ mode: "stage", settingsPath: settings, launcherPath: launcher });
    assert(stage1.changed === true && typeof stage1.backupPath === "string", "stage writes and backs up");
    assert(!JSON.stringify(stage1).includes("alpha"), "summary never leaks existing provider entries");
    assert((lstatSync(settings).mode & 0o777) === 0o600, "settings stays 0600");
    assert((lstatSync(stage1.backupPath).mode & 0o777) === 0o600, "backup is 0600");
    assert(readFileSync(stage1.backupPath).equals(originalBytes), "backup holds original bytes");
    const stagedDoc = JSON.parse(readFileSync(settings, "utf8"));
    assert(
      isDeepStrictEqual(stagedDoc.providerInstances.iiiChatgpt, stagedEntry(launcher)),
      "stage adds exact disabled entry",
    );
    assert(stagedDoc.providerInstances.iiiChatgpt.enabled === false, "stage disables provider");
    assert(stagedDoc.providerInstances.iiiChatgpt.config.enabled === false, "stage disables provider config");
    assert(isDeepStrictEqual(stagedDoc.providerInstances.alpha, original.providerInstances.alpha), "stage preserves alpha");
    assert(isDeepStrictEqual(stagedDoc.providerInstances.beta, original.providerInstances.beta), "stage preserves beta");
    assert(isDeepStrictEqual(stagedDoc.other, original.other), "stage preserves other keys");
    assert(stagedDoc.theme === original.theme, "stage preserves scalar keys");

    const stageBytes = readFileSync(settings);
    const stage2 = runProviderRegistration({ mode: "stage", settingsPath: settings, launcherPath: launcher });
    assert(stage2.changed === false && stage2.backupPath === null, "re-stage is idempotent");
    assert(readFileSync(settings).equals(stageBytes), "re-stage leaves bytes untouched");

    const apply1 = runProviderRegistration({ mode: "apply", settingsPath: settings, launcherPath: launcher });
    assert(apply1.changed === true && typeof apply1.backupPath === "string", "apply enables staged entry");
    const appliedDoc = JSON.parse(readFileSync(settings, "utf8"));
    assert(
      isDeepStrictEqual(appliedDoc.providerInstances.iiiChatgpt, desiredEntry(launcher)),
      "apply produces exact enabled entry",
    );
    assert(appliedDoc.providerInstances.iiiChatgpt.enabled === true, "apply enables provider");
    assert(appliedDoc.providerInstances.iiiChatgpt.config.enabled === true, "apply enables provider config");
    assert(isDeepStrictEqual(appliedDoc.providerInstances.alpha, original.providerInstances.alpha), "apply preserves alpha");
    assert(isDeepStrictEqual(appliedDoc.providerInstances.beta, original.providerInstances.beta), "apply preserves beta");
    assert(isDeepStrictEqual(appliedDoc.other, original.other), "apply preserves other keys");

    const apply2 = runProviderRegistration({ mode: "apply", settingsPath: settings, launcherPath: launcher });
    assert(apply2.changed === false && apply2.backupPath === null, "re-apply is idempotent");

    const remove1 = runProviderRegistration({ mode: "remove", settingsPath: settings, launcherPath: launcher });
    assert(remove1.changed === true && typeof remove1.backupPath === "string", "remove deletes only iiiChatgpt");
    const removedDoc = JSON.parse(readFileSync(settings, "utf8"));
    assert(!hasOwn(removedDoc.providerInstances, "iiiChatgpt"), "remove clears iiiChatgpt");
    assert(isDeepStrictEqual(removedDoc.providerInstances.alpha, original.providerInstances.alpha), "remove preserves alpha");
    assert(isDeepStrictEqual(removedDoc.providerInstances.beta, original.providerInstances.beta), "remove preserves beta");
    assert(isDeepStrictEqual(removedDoc.other, original.other), "remove preserves other keys");
    const remove2 = runProviderRegistration({ mode: "remove", settingsPath: settings, launcherPath: launcher });
    assert(remove2.changed === false, "second remove is a no-op");

    // Conflict refusal: existing iiiChatgpt differs from both staged and desired.
    const conflictSettings = join(root, "conflict.json");
    const conflicted = JSON.parse(JSON.stringify(original));
    conflicted.providerInstances.iiiChatgpt = { ...desiredEntry(launcher), displayName: "Other" };
    const conflictedBytes = Buffer.from(JSON.stringify(conflicted, null, 2) + "\n", "utf8");
    writeFileSync(conflictSettings, conflictedBytes, { mode: 0o600 });
    expectThrow(
      () => runProviderRegistration({ mode: "stage", settingsPath: conflictSettings, launcherPath: launcher }),
      /conflicting/,
      "stage refuses conflicting iiiChatgpt",
    );
    expectThrow(
      () => runProviderRegistration({ mode: "apply", settingsPath: conflictSettings, launcherPath: launcher }),
      /conflicting/,
      "apply refuses conflicting iiiChatgpt",
    );
    assert(readFileSync(conflictSettings).equals(conflictedBytes), "conflict refusal leaves settings untouched");

    // Symlink refusal.
    const symlinkTarget = join(root, "symlink-target.json");
    const symlinkPath = join(root, "symlink-settings.json");
    writeFileSync(symlinkTarget, originalBytes, { mode: 0o600 });
    symlinkSync(symlinkTarget, symlinkPath);
    expectThrow(
      () => runProviderRegistration({ mode: "apply", settingsPath: symlinkPath, launcherPath: launcher }),
      /symlink/,
      "apply refuses symlinked settings",
    );
    assert(readFileSync(symlinkTarget).equals(originalBytes), "symlink target untouched");
    assert(lstatSync(symlinkPath).isSymbolicLink(), "symlink remains a symlink");

    // Re-compare before rename: external modification aborts and removes temp file.
    const raceSettings = join(root, "race.json");
    writeFileSync(raceSettings, originalBytes, { mode: 0o600 });
    const externalBytes = Buffer.from(JSON.stringify({ external: true }, null, 2) + "\n", "utf8");
    expectThrow(
      () =>
        runProviderRegistration({
          mode: "apply",
          settingsPath: raceSettings,
          launcherPath: launcher,
          onBeforeRename: () => {
            writeFileSync(raceSettings, externalBytes, { mode: 0o600 });
          },
        }),
      /changed during update/,
      "concurrent settings change is detected before rename",
    );
    assert(readFileSync(raceSettings).equals(externalBytes), "external change is not overwritten");
    assert(
      !readdirSync(root).some((name) => name.startsWith(".race.json.tmp-")),
      "aborted update removes temp file",
    );

    // Invalid JSON and malformed providerInstances are refused without leaking content.
    const badJson = join(root, "bad.json");
    writeFileSync(badJson, "{\"secret\": \"do-not-print\"", { mode: 0o600 });
    expectThrow(
      () => runProviderRegistration({ mode: "apply", settingsPath: badJson, launcherPath: launcher }),
      /not valid JSON/,
      "invalid JSON is refused",
    );
    assert(!readFileSync(badJson, "utf8").includes("iiiChatgpt"), "invalid JSON file untouched");

    const badShape = join(root, "bad-shape.json");
    writeFileSync(badShape, "{\"providerInstances\":[]}\n", { mode: 0o600 });
    expectThrow(
      () => runProviderRegistration({ mode: "apply", settingsPath: badShape, launcherPath: launcher }),
      /providerInstances must be an object/,
      "non-object providerInstances is refused",
    );

    // Launcher checks.
    const missingLauncher = join(root, "missing-launcher.sh");
    expectThrow(
      () => runProviderRegistration({ mode: "apply", settingsPath: settings, launcherPath: missingLauncher }),
      /launcher/,
      "missing launcher is refused",
    );
    const nonExecLauncher = join(root, "non-exec-launcher.sh");
    writeFileSync(nonExecLauncher, "#!/bin/sh\n", { mode: 0o600 });
    expectThrow(
      () => runProviderRegistration({ mode: "stage", settingsPath: settings, launcherPath: nonExecLauncher }),
      /not executable/,
      "non-executable launcher is refused",
    );

    process.stdout.write("register-t3-provider selfcheck ok: " + checks + " checks\n");
  } finally {
    try {
      rmSync(root, { recursive: true, force: true });
    } catch {
      // ignore cleanup failure
    }
  }
}

function main() {
  try {
    const parsed = parseCliArgs(process.argv.slice(2));
    if (parsed.selfcheck) {
      selfcheck();
      return;
    }
    if (parsed.help) {
      process.stdout.write(usage() + "\n");
      return;
    }
    const result = runProviderRegistration(parsed);
    process.stdout.write(JSON.stringify(result) + "\n");
  } catch (err) {
    const message = err && err.safe ? err.message : "operation failed";
    process.stderr.write("register-t3-provider: " + message + "\n");
    process.exitCode = 1;
  }
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main();
}

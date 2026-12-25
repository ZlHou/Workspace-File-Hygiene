#!/usr/bin/env node
/**
 * Compatibility test matrix runner for workspace-file-hygiene against @deepseek-ai/dsh.
 *
 * Usage:
 *   node scripts/test_dsh_compat.mjs                         # representative versions across all release lines
 *   node scripts/test_dsh_compat.mjs --versions 0.3.0-rc.4,0.4.0-alpha.1
 *   node scripts/test_dsh_compat.mjs --all                   # sweep every version published on npm
 *   node scripts/test_dsh_compat.mjs --keep                  # keep temp install directories
 */
import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import { mkdtempSync, rmSync, existsSync, readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const DEFAULT_VERSIONS = [
	"0.0.1-rc.5",
	"0.1.0-rc.8",
	"0.1.5-rc.3",
	"0.2.0-rc.2",
	"0.2.1-rc.5",
	"0.2.2-rc.5",
	"0.2.3-alpha.4",
	"0.3.0-rc.4",
	"0.3.0-rc.5",
	"0.4.0-alpha.1",
];

function parseArgs(argv) {
	const opts = { versions: null, all: false, keep: false, jsonOut: null, tgz: null };
	for (let i = 0; i < argv.length; i += 1) {
		const arg = argv[i];
		if (arg === "--all") opts.all = true;
		else if (arg === "--keep") opts.keep = true;
		else if (arg === "--versions" && argv[i + 1]) opts.versions = argv[++i].split(",").map((s) => s.trim()).filter(Boolean);
		else if (arg === "--json" && argv[i + 1]) opts.jsonOut = resolve(argv[++i]);
		else if (arg === "--tgz" && argv[i + 1]) opts.tgz = resolve(argv[++i]);
		else if (arg === "--help" || arg === "-h") {
			console.log("Usage: node scripts/test_dsh_compat.mjs [--all | --versions v1,v2] [--tgz path] [--json out.json] [--keep]");
			process.exit(0);
		}
	}
	return opts;
}

function getAllDshVersions() {
	const raw = execFileSync("npm", ["view", "@deepseek-ai/dsh", "versions", "--json"], { encoding: "utf8" });
	const parsed = JSON.parse(raw);
	return Array.isArray(parsed) ? parsed : [parsed];
}

function packTarball(repoRoot, workDir) {
	mkdirSync(workDir, { recursive: true });
	const out = execFileSync("npm", ["pack", "--pack-destination", workDir, "--json"], {
		cwd: repoRoot,
		encoding: "utf8",
	});
	const meta = JSON.parse(out);
	const item = Array.isArray(meta) ? meta[0] : (meta?.filename ? meta : Object.values(meta ?? {})[0]);
	const filename = item?.filename ?? (typeof item === "string" ? item : undefined);
	assert.ok(filename, "npm pack did not return filename");
	return join(workDir, filename);
}

function shortErr(res) {
	const text = `${res.stderr ?? ""}\n${res.stdout ?? ""}`.trim();
	const lines = text.split("\n").map((l) => l.trim()).filter(Boolean);
	return lines.slice(-2).join(" | ").slice(0, 180) || `exit ${res.status}`;
}

async function testRuntimeMount(dshPrefix, repoRoot) {
	const cordisPath = join(dshPrefix, "node_modules", "@deepseek-ai", "cordis", "lib", "index.js");
	const skillPath = join(dshPrefix, "node_modules", "@deepseek-ai", "dsh-skill", "lib", "index.js");
	if (!existsSync(cordisPath) || !existsSync(skillPath)) {
		return { status: "skip", note: "cordis/dsh-skill entry not found" };
	}
	const script = `
import assert from "node:assert/strict";
import { Context } from ${JSON.stringify(pathToFileURL(cordisPath).href)};
import SkillRegistry, * as skillMod from ${JSON.stringify(pathToFileURL(skillPath).href)};
import * as plugin from ${JSON.stringify(pathToFileURL(join(repoRoot, "lib/index.js")).href)};

const Registry = SkillRegistry || skillMod.SkillRegistry;
const ctx = new Context();
ctx.plugin(Registry);
const fiber = ctx.plugin(plugin);
await new Promise((r) => setTimeout(r, 120));

let found = false;
if (typeof ctx.skills?.snapshot === "function") {
  const snap = await ctx.skills.snapshot({ cwd: process.cwd() });
  found = snap.skills?.some((s) => s.name === "workspace-file-hygiene") ?? false;
} else if (typeof ctx.skills?.list === "function") {
  const list = await ctx.skills.list({ cwd: process.cwd() });
  found = list?.some((s) => s.name === "workspace-file-hygiene") ?? false;
}
assert.equal(found, true, "workspace-file-hygiene not registered in ctx.skills");
const def = await ctx.skills.get("workspace-file-hygiene", { cwd: process.cwd() });
assert.ok(def?.content?.includes("AI代码文件结构规范"), "skill body missing expected title");
assert.equal(def.source, "bundled");
if (typeof fiber?.dispose === "function") await fiber.dispose();
console.log("OK");
`;
	const res = spawnSync(process.execPath, ["--input-type=module", "-e", script], {
		encoding: "utf8",
		timeout: 30000,
	});
	if (res.status === 0 && res.stdout.includes("OK")) {
		return { status: "pass", note: "mounted, loaded & disposed" };
	}
	return { status: "fail", note: shortErr(res) };
}

async function testVersion(version, tgzPath, repoRoot, keep) {
	const dir = mkdtempSync(join(tmpdir(), `dsh-compat-${version}-`));
	const dshPrefix = join(dir, "dsh");
	const dshHome = join(dir, "dsh-home");
	mkdirSync(dshPrefix, { recursive: true });
	mkdirSync(dshHome, { recursive: true });

	const result = {
		version,
		nodeRequired: "",
		install: "skip",
		pluginAdd: "skip",
		dumpConfig: "skip",
		runtimeMount: "skip",
		note: "",
	};

	try {
		writeFileSync(join(dshPrefix, "package.json"), JSON.stringify({ name: "dsh-compat-runner", private: true }) + "\n", "utf8");
		const inst = spawnSync(
			"pnpm",
			["--dir", dshPrefix, "add", "--ignore-scripts", "--no-strict-peer-dependencies", "--config.node-linker=hoisted", `@deepseek-ai/dsh@${version}`],
			{
				encoding: "utf8",
				timeout: 180000,
			},
		);
		if (inst.status !== 0) {
			result.install = "fail";
			result.note = shortErr(inst);
			return result;
		}
		result.install = "pass";
		try {
			const pkgJson = JSON.parse(readFileSync(join(dshPrefix, "node_modules", "@deepseek-ai", "dsh", "package.json"), "utf8"));
			result.nodeRequired = pkgJson.engines?.node ?? "";
		} catch {
			// ignore
		}

		const dshBin = join(dshPrefix, "node_modules", ".bin", "dsh");
		const env = { ...process.env, DSH_HOME: dshHome };

		const add = spawnSync(dshBin, ["plugin", "--profile", "compat", "add", tgzPath], {
			encoding: "utf8",
			env,
			timeout: 120000,
		});
		if (add.status !== 0) {
			result.pluginAdd = "fail";
			result.note = shortErr(add);
			return result;
		}
		result.pluginAdd = "pass";

		const dump = spawnSync(dshBin, ["--profile", "compat", "--dump-config"], {
			encoding: "utf8",
			env,
			timeout: 60000,
		});
		if (dump.status !== 0) {
			result.dumpConfig = "fail";
			result.note = shortErr(dump);
		} else if (!dump.stdout.includes("workspace-file-hygiene")) {
			result.dumpConfig = "fail";
			result.note = "workspace-file-hygiene missing from --dump-config";
		} else {
			result.dumpConfig = "pass";
		}

		const rt = await testRuntimeMount(dshPrefix, repoRoot);
		result.runtimeMount = rt.status;
		if (rt.status === "fail" && !result.note) result.note = rt.note;
		if (rt.status === "skip" && !result.note) result.note = rt.note;

		return result;
	} finally {
		if (!keep) {
			rmSync(dir, { recursive: true, force: true });
		}
	}
}

async function main() {
	const opts = parseArgs(process.argv.slice(2));
	const repoRoot = resolve(import.meta.dirname, "..");
	const versions = opts.all ? getAllDshVersions() : (opts.versions ?? DEFAULT_VERSIONS);
	const tmpPackDir = opts.tgz ? null : mkdtempSync(join(tmpdir(), "wfh-pack-"));
	const tgzPath = opts.tgz ?? packTarball(repoRoot, tmpPackDir);

	console.log(`Testing workspace-file-hygiene tarball: ${tgzPath}`);
	console.log(`Node: ${process.version} | Versions to test: ${versions.length}\n`);

	const results = [];
	for (const v of versions) {
		process.stdout.write(`Testing @deepseek-ai/dsh@${v} ... `);
		const r = await testVersion(v, tgzPath, repoRoot, opts.keep);
		results.push(r);
		console.log(`install=${r.install} add=${r.pluginAdd} dump=${r.dumpConfig} runtime=${r.runtimeMount}${r.note ? ` (${r.note})` : ""}`);
	}

	if (tmpPackDir && !opts.keep) {
		rmSync(tmpPackDir, { recursive: true, force: true });
	}

	console.log("\n| DSH Version | Node Engine | Install | `plugin add` | `--dump-config` | Runtime Mount | Notes |");
	console.log("| --- | --- | --- | --- | --- | --- | --- |");
	for (const r of results) {
		console.log(`| \`${r.version}\` | ${r.nodeRequired || "-"} | ${r.install} | ${r.pluginAdd} | ${r.dumpConfig} | ${r.runtimeMount} | ${r.note || "-"} |`);
	}

	if (opts.jsonOut) {
		writeFileSync(opts.jsonOut, JSON.stringify({ node: process.version, results }, null, 2) + "\n", "utf8");
		console.log(`\nSaved JSON report to ${opts.jsonOut}`);
	}

	const failed = results.filter((r) => r.pluginAdd === "fail" || r.dumpConfig === "fail" || r.runtimeMount === "fail");
	if (failed.length > 0) {
		process.exitCode = 1;
	}
}

main().catch((err) => {
	console.error(err);
	process.exit(1);
});

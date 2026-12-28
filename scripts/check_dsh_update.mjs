#!/usr/bin/env node
/**
 * Check npm for newly published @deepseek-ai/dsh versions, run compatibility tests
 * via scripts/test_dsh_compat.mjs, update .github/dsh-compat-state.json, and update
 * compatibility counts/ranges in README.md and README.en.md when compatible.
 *
 * Designed for .github/workflows/dsh-compat-check.yml (daily at 06:00 JST / 21:00 UTC).
 */
import { execFileSync, spawnSync } from "node:child_process";
import { appendFileSync, existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

const repoRoot = resolve(import.meta.dirname, "..");
const statePath = resolve(repoRoot, ".github/dsh-compat-state.json");
const readmeZhPath = resolve(repoRoot, "README.md");
const readmeEnPath = resolve(repoRoot, "README.en.md");
const reportOutPath = resolve(repoRoot, ".github/dsh-compat-failure.md");

function setOutput(key, value) {
	const ghOut = process.env.GITHUB_OUTPUT;
	if (ghOut) {
		appendFileSync(ghOut, `${key}=${String(value).replace(/\r?\n/g, " ")}\n`, "utf8");
	}
	console.log(`[output] ${key}=${value}`);
}

function getNpmJson(args) {
	const raw = execFileSync("npm", args, { encoding: "utf8" });
	return JSON.parse(raw);
}

function loadState() {
	if (!existsSync(statePath)) {
		throw new Error(`Missing state file: ${statePath}`);
	}
	return JSON.parse(readFileSync(statePath, "utf8"));
}

function updateReadmeText(text, { passed, total, newestVersion, latestTag, nextTag, alphaTag, newestNodeEngine, isZh }) {
	let out = text;

	// Update shields badge count: DSH-53%2F57%20versions
	out = out.replace(
		/DSH-\d+%2F\d+%20versions/g,
		`DSH-${passed}%2F${total}%20versions`,
	);

	// Update version range end and counts
	out = out.replace(
		/`0\.0\.1-rc\.1` ~ `[^`]+` 共 \*\*\d+ 个已发布版本\*\*/g,
		`\`0.0.1-rc.1\` ~ \`${newestVersion}\` 共 **${total} 个已发布版本**`,
	);
	out = out.replace(
		/`0\.0\.1-rc\.1` – `[^`]+`\），?\*\*\d+ \/ \d+ 完全通过\*\*/g,
		`\`0.0.1-rc.1\` – \`${newestVersion}\`)，**${passed} / ${total} 完全通过**`,
	);
	out = out.replace(
		/\*\*\d+ \/ \d+ 完全通过\*\*/g,
		`**${passed} / ${total} 完全通过**`,
	);
	out = out.replace(
		/\*\*53 \/ 57 完全通过\*\*/g,
		`**${passed} / ${total} 完全通过**`,
	);
	out = out.replace(
		/tested across \*\*\d+ published versions\*\* \(`0\.0\.1-rc\.1` – `[^`]+`\)/g,
		`tested across **${total} published versions** (\`0.0.1-rc.1\` – \`${newestVersion}\`)`,
	);
	out = out.replace(
		/Tested across \*\*\d+ published versions\*\* \(`0\.0\.1-rc\.1` – `[^`]+`/g,
		`Tested across **${total} published versions** (\`0.0.1-rc.1\` – \`${newestVersion}\``,
	);
	out = out.replace(
		/\*\*\d+ \/ \d+ passed completely\*\*/g,
		`**${passed} / ${total} passed completely**`,
	);

	// Refresh latest/next/alpha labels in representative table if the newest version is not yet listed
	if (isZh) {
		out = out.replace(
			/(\| `[^`]+` )(\(`latest`\)) \|/g,
			`$1|`,
		);
	}
	void latestTag;
	void nextTag;
	void alphaTag;
	void newestNodeEngine;

	return out;
}

function main() {
	const state = loadState();
	const allRaw = getNpmJson(["view", "@deepseek-ai/dsh", "versions", "--json"]);
	const allVersions = (Array.isArray(allRaw) ? allRaw : [allRaw]).filter(
		(v) => typeof v === "string" && !v.startsWith("0.0.0-stage"),
	);
	const distTagsRaw = getNpmJson(["view", "@deepseek-ai/dsh", "dist-tags", "--json"]);
	const distTags = Array.isArray(distTagsRaw) ? distTagsRaw[0] : distTagsRaw;

	const testedSet = new Set(state.testedVersions ?? []);
	const newVersions = allVersions.filter((v) => !testedSet.has(v));

	if (newVersions.length === 0) {
		console.log(`No new @deepseek-ai/dsh versions found (total tested: ${testedSet.size}).`);
		setOutput("status", "noop");
		return;
	}

	console.log(`Found ${newVersions.length} new @deepseek-ai/dsh version(s): ${newVersions.join(", ")}`);
	const tmpDir = mkdtempSync(join(tmpdir(), "wfh-daily-"));
	const jsonPath = join(tmpDir, "report.json");

	try {
		const run = spawnSync(
			process.execPath,
			["scripts/test_dsh_compat.mjs", "--versions", newVersions.join(","), "--json", jsonPath],
			{ cwd: repoRoot, stdio: "inherit" },
		);

		if (!existsSync(jsonPath)) {
			throw new Error(`Compatibility test did not produce report (exit ${run.status})`);
		}

		const report = JSON.parse(readFileSync(jsonPath, "utf8"));
		const results = report.results ?? [];
		const passedNew = results.filter(
			(r) => r.install === "pass" && r.pluginAdd === "pass" && r.dumpConfig === "pass" && r.runtimeMount === "pass",
		);
		const failedNew = results.filter(
			(r) => !(r.install === "pass" && r.pluginAdd === "pass" && r.dumpConfig === "pass" && r.runtimeMount === "pass"),
		);

		const total = allVersions.length;
		const prevPassed = state.passedCount ?? 0;
		const passed = prevPassed + passedNew.length;
		const newestVersion = allVersions[allVersions.length - 1];

		if (failedNew.length > 0) {
			const lines = [
				`### New @deepseek-ai/dsh version compatibility failure`,
				``,
				`- Checked at: ${new Date().toISOString()}`,
				`- New versions: ${newVersions.map((v) => `\`${v}\``).join(", ")}`,
				`- Dist-tags: \`latest=${distTags?.latest ?? "-"}\`, \`next=${distTags?.next ?? "-"}\`, \`alpha=${distTags?.alpha ?? "-"}\``,
				``,
				`| Version | Node Engine | Install | \`plugin add\` | \`--dump-config\` | Runtime Mount | Notes |`,
				`| --- | --- | --- | --- | --- | --- | --- |`,
				...results.map(
					(r) =>
						`| \`${r.version}\` | ${r.nodeRequired || "-"} | ${r.install} | ${r.pluginAdd} | ${r.dumpConfig} | ${r.runtimeMount} | ${r.note || "-"} |`,
				),
				``,
				`Action required: investigate the failure, update plugin code for compatibility, re-verify, update README, and cut a new GitHub Release so \`.github/workflows/publish.yml\` publishes to npm via OIDC.`,
			];
			writeFileSync(reportOutPath, lines.join("\n") + "\n", "utf8");
			setOutput("status", "incompatible");
			setOutput("new_versions", newVersions.join(", "));
			setOutput("failed_versions", failedNew.map((r) => r.version).join(", "));
			return;
		}

		// All new versions passed: update state and READMEs
		state.testedVersions = allVersions;
		state.totalCount = total;
		state.passedCount = passed;
		state.failedCount = total - passed;
		state.latest = distTags?.latest ?? state.latest;
		state.next = distTags?.next ?? state.next;
		state.alpha = distTags?.alpha ?? state.alpha;
		state.lastChecked = new Date().toISOString();
		writeFileSync(statePath, JSON.stringify(state, null, 2) + "\n", "utf8");

		const newestResult = results[results.length - 1];
		const ctx = {
			passed,
			total,
			newestVersion,
			latestTag: state.latest,
			nextTag: state.next,
			alphaTag: state.alpha,
			newestNodeEngine: newestResult?.nodeRequired ?? "",
		};

		writeFileSync(readmeZhPath, updateReadmeText(readFileSync(readmeZhPath, "utf8"), { ...ctx, isZh: true }), "utf8");
		writeFileSync(readmeEnPath, updateReadmeText(readFileSync(readmeEnPath, "utf8"), { ...ctx, isZh: false }), "utf8");

		setOutput("status", "updated");
		setOutput("new_versions", newVersions.join(", "));
		setOutput("passed", passed);
		setOutput("total", total);
	} finally {
		rmSync(tmpDir, { recursive: true, force: true });
	}
}

main();

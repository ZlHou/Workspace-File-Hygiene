import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";

const PROVIDER_NAME = "workspace-file-hygiene";
const SKILL_NAME = "workspace-file-hygiene";
const BUNDLED_SKILL_RANK = 600;
const SKILL_DIR_URL = new URL("../skills/workspace-file-hygiene/", import.meta.url);
const SKILL_MD_URL = new URL("../skills/workspace-file-hygiene/SKILL.md", import.meta.url);
const RESOURCE_BASE = {
	kind: "directory",
	path: fileURLToPath(SKILL_DIR_URL),
};

const DEFAULT_DESCRIPTION =
	"AI代码文件结构规范（Workspace File Hygiene）：文件系统优先、兼容无 Git 目录与 JSON 报告的 AI 代码与文档目录卫生规范，拦截纯数字命名、tmpclaude-*、序号/副本后缀、临时文件、产物层污染、根目录散落、空目录与过深层级。";

function parseSkillMarkdown(raw) {
	const normalized = raw.replace(/\r\n/g, "\n");
	if (!normalized.startsWith("---\n")) {
		return { name: SKILL_NAME, description: DEFAULT_DESCRIPTION, body: normalized.trim() };
	}
	const endIdx = normalized.indexOf("\n---\n", 4);
	if (endIdx === -1) {
		return { name: SKILL_NAME, description: DEFAULT_DESCRIPTION, body: normalized.trim() };
	}
	const frontmatter = normalized.slice(4, endIdx);
	const body = normalized.slice(endIdx + 5).trim();
	let skillName = SKILL_NAME;
	let description = DEFAULT_DESCRIPTION;
	for (const line of frontmatter.split("\n")) {
		const trimmed = line.trim();
		if (trimmed.startsWith("name:")) {
			const val = trimmed.slice(5).trim().replace(/^['"]|['"]$/g, "");
			if (val) skillName = val;
		} else if (trimmed.startsWith("description:")) {
			const val = trimmed.slice(12).trim().replace(/^['"]|['"]$/g, "");
			if (val) description = val;
		}
	}
	return { name: skillName, description, body };
}

async function loadSkill() {
	const raw = await readFile(SKILL_MD_URL, "utf8");
	return parseSkillMarkdown(raw);
}

const provider = {
	name: PROVIDER_NAME,
	async list() {
		const skill = await loadSkill();
		return [
			{
				name: skill.name,
				description: skill.description,
				invocation: {
					modelInvocable: true,
					userInvocable: true,
				},
				provider: PROVIDER_NAME,
				source: "bundled",
				resourceBase: RESOURCE_BASE,
				rank: BUNDLED_SKILL_RANK,
				locator: SKILL_MD_URL,
			},
		];
	},
	async get(_candidate) {
		const skill = await loadSkill();
		return {
			name: skill.name,
			description: skill.description,
			invocation: {
				modelInvocable: true,
				userInvocable: true,
			},
			provider: PROVIDER_NAME,
			source: "bundled",
			resourceBase: RESOURCE_BASE,
			content: skill.body,
		};
	},
};

/** Cordis plugin name. */
export const name = "workspace-file-hygiene";

/** Service required by the bundled skill provider. */
export const inject = ["skills"];

/**
 * Register the bundled `workspace-file-hygiene` skill on `ctx.skills`.
 * Uses `registerProvider` on current DSH releases and falls back to `register`
 * if running against an older registry implementation.
 */
export function apply(ctx) {
	if (typeof ctx.skills.registerProvider === "function") {
		ctx.skills.registerProvider(() => provider);
		return;
	}
	if (typeof ctx.skills.register === "function") {
		loadSkill()
			.then((skill) => {
				ctx.skills.register({
					name: skill.name,
					description: skill.description,
					invocation: {
						modelInvocable: true,
						userInvocable: true,
					},
					provider: "runtime",
					source: "bundled",
					resourceBase: RESOURCE_BASE,
					content: skill.body,
				});
			})
			.catch((err) => {
				ctx.logger?.warn?.(`[workspace-file-hygiene] failed to load SKILL.md: ${err?.message ?? err}`);
			});
	}
}

export default { name, inject, apply };

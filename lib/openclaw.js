/**
 * OpenClaw plugin entry for workspace-file-hygiene.
 *
 * Skills are declared statically in openclaw.plugin.json ("skills": ["./skills"]),
 * so no runtime filesystem, network, subprocess, or environment access is needed.
 */
export const id = "workspace-file-hygiene";
export const name = "Workspace File Hygiene";

export function register(_api) {
	// Skill content is loaded by OpenClaw directly from openclaw.plugin.json -> skills.
}

export default { id, name, register };

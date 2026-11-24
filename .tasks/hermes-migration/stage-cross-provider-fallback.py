#!/usr/bin/env python3
"""Stage a hash-guarded 2026.11.2 cron inference fix; never activate it."""
import difflib
import hashlib
import json
import os
from pathlib import Path

home = Path.home()
dist = home / ".openclaw/runtime/node_modules/openclaw/dist"
stage = home / ".local/state/hermes-migration/cross-provider-fallback-20261115-v3"
expected = {
    "run-admission-BcQNsx3J.mjs": "620c8aa77234b25e3b9b45c012b9aa1bd3e36db16ad82c8f14dc4a8797d7a746",
    "run-executor.runtime-A8Y7ZF-V.mjs": "e9633f3a7405ced6777b07c7d0e64c809757015bbc28859c3387b442ec449f7a",
    "agent-runner-run-D5_C48CD.mjs": "5419cd6c13401e98634e1dbfda5d184109e2ade98a97bcf4a5155b526473b1c2",
    "run-entry-CXtx3GaL.mjs": "2c2b4a38cd13952b2d9159b7edddb031c47b57c549073d3a7a58944c52be32fd",
    "model-fallback-runner-DC_EqCLW.mjs": "bd5483ad6db9c993dda0bfa39e0d29f0148123a69eb4e5914cb9272cf4ecd5c4",
}
originals = {}
for name, digest in expected.items():
    raw = (dist / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise SystemExit(f"Unexpected installed hash for {name}; no files changed")
    originals[name] = raw.decode()
if stage.exists():
    raise SystemExit("Staging directory already exists; refusing overwrite")

def replace_once(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        raise ValueError(f"Expected exactly one occurrence: {old[:110]!r}; found {text.count(old)}")
    return text.replace(old, new, 1)

name = "run-admission-BcQNsx3J.mjs"
s = originals[name]
s = replace_once(s, "\treturn {\n\t\trunParams: {\n", "\tconst boundRunParams = {\n")
s = replace_once(s, "\t\t\tauthProfileIdSource: binding.source\n\t\t},\n\t\tassertCandidate(provider, cliExecution) {\n\t\t\tif (provider !== binding.provider) throw incompatibleCandidateError(cliExecution);\n\t\t\tauthorization.assertCurrent();\n\t\t},\n\t\tasync resolveCliAuthProfile(resolve) {\n", """\t\t\tauthProfileIdSource: binding.source
\t};
\tconst fallbackRunParams = {
\t\tauthProfileId: void 0,
\t\tauthProfileBinding: void 0,
\t\tallowAuthProfileFallback: void 0,
\t\tonSuccessfulAuthProfile: void 0,
\t\tauthProfileIdSource: void 0
\t};
\tconst forCandidate = (provider, isFallbackRetry) => {
\t\tif (provider === binding.provider) return boundRunParams;
\t\tif (isFallbackRetry !== true) throw incompatibleCandidateError(false);
\t\treturn fallbackRunParams;
\t};
\treturn {
\t\trunParams: boundRunParams,
\t\tforCandidate,
\t\tassertCandidate(provider, cliExecution, isFallbackRetry = false) {
\t\t\tif (provider !== binding.provider) {
\t\t\t\tif (isFallbackRetry !== true) throw incompatibleCandidateError(cliExecution);
\t\t\t\treturn;
\t\t\t}
\t\t\tauthorization.assertCurrent();
\t\t},
\t\tasync resolveCliAuthProfile(resolve, provider = binding.provider, isFallbackRetry = false) {
\t\t\tif (provider !== binding.provider) {
\t\t\t\tif (isFallbackRetry !== true) throw incompatibleCandidateError(true);
\t\t\t\treturn await resolve(void 0);
\t\t\t}
""")
patched = {name: s}

name = "run-executor.runtime-A8Y7ZF-V.mjs"
s = originals[name]
s = replace_once(s, "inference?.assertCandidate(providerOverride, cliExecution);", "inference?.assertCandidate(providerOverride, cliExecution, runOptions.isFallbackRetry);")
s = replace_once(s, "inference.resolveCliAuthProfile(resolveForwardedProfile)", "inference.resolveCliAuthProfile(resolveForwardedProfile, providerOverride, runOptions.isFallbackRetry)")
s = replace_once(s, "inference.runParams.authProfileBinding?.assertCurrent();", "inference.forCandidate(providerOverride, runOptions.isFallbackRetry).authProfileBinding?.assertCurrent();")
s = replace_once(s, "\t\t\t\t\tconst { runEmbeddedAgent } = await cronEmbeddedRuntimeLoader.load();", "\t\t\t\t\tconst candidateBinding = binding?.provider === providerOverride ? binding : void 0;\n\t\t\t\t\tconst { runEmbeddedAgent } = await cronEmbeddedRuntimeLoader.load();")
s = replace_once(s, "authProfileId: binding?.profileId ?? params.liveSelection.authProfileId,", "authProfileId: binding ? candidateBinding?.profileId : params.liveSelection.authProfileId,")
s = replace_once(s, "...binding && inferenceAuthorization ? {\n\t\t\t\t\t\t\tauthProfileBinding: {\n\t\t\t\t\t\t\t\tprofileId: binding.profileId,\n\t\t\t\t\t\t\t\tauthRequirement: binding.authRequirement,", "...candidateBinding && inferenceAuthorization ? {\n\t\t\t\t\t\t\tauthProfileBinding: {\n\t\t\t\t\t\t\t\tprofileId: candidateBinding.profileId,\n\t\t\t\t\t\t\t\tauthRequirement: candidateBinding.authRequirement,")
s = replace_once(s, "if (profileId !== binding.profileId) throw new Error(\"Automation inference account changed during execution.\");", "if (profileId !== candidateBinding.profileId) throw new Error(\"Automation inference account changed during execution.\");")
s = replace_once(s, "authProfileIdSource: binding?.source ?? (params.liveSelection.authProfileId ? params.liveSelection.authProfileIdSource : void 0),", "authProfileIdSource: binding ? candidateBinding?.source : (params.liveSelection.authProfileId ? params.liveSelection.authProfileIdSource : void 0),")
patched[name] = s

name = "agent-runner-run-D5_C48CD.mjs"
s = originals[name]
s = replace_once(s, "params.scheduledInference?.assertCandidate(params.provider, true);", "params.scheduledInference?.assertCandidate(params.provider, true, params.isFallbackRetry);")
s = replace_once(s, "scheduledInference.resolveCliAuthProfile(async (selected) =>", "scheduledInference.resolveCliAuthProfile(async (selected) =>")  # confirm call site
old = """\t\t}) : void 0) : allowCliAuthProfileForwarding ? await resolveCliExecutionAuthProfileId({"""
new = """\t\t}) : void 0, params.provider, params.isFallbackRetry) : allowCliAuthProfileForwarding ? await resolveCliExecutionAuthProfileId({"""
s = replace_once(s, old, new)
s = replace_once(s, "scheduledInference.runParams.authProfileBinding?.assertCurrent();", "scheduledInference.forCandidate(params.provider, params.isFallbackRetry).authProfileBinding?.assertCurrent();")
s = replace_once(s, "\tconst embeddedRunProvider = resolveOpenAIRuntimeProvider({\n\t\tprovider: params.provider,", "\tconst candidateInferenceParams = params.scheduledInference?.forCandidate(params.provider, params.isFallbackRetry);\n\tconst candidateAuthProfileId = candidateInferenceParams ? candidateInferenceParams.authProfileId : runBaseParams.authProfileId;\n\tconst embeddedRunProvider = resolveOpenAIRuntimeProvider({\n\t\tprovider: params.provider,")
s = replace_once(s, 'authProfileProvider: runBaseParams.authProfileId?.split(":", 1)[0],\n\t\tauthProfileId: runBaseParams.authProfileId,', 'authProfileProvider: candidateAuthProfileId?.split(":", 1)[0],\n\t\tauthProfileId: candidateAuthProfileId,')
s = replace_once(s, "...params.scheduledInference?.runParams,", "...candidateInferenceParams,")
s = replace_once(s, "params.scheduledInference?.runParams.onSuccessfulAuthProfile?.(profileId);", "candidateInferenceParams?.onSuccessfulAuthProfile?.(profileId);")
s = replace_once(s, "params.scheduledInference?.assertCandidate(params.provider, false);", "params.scheduledInference?.assertCandidate(params.provider, false, params.isFallbackRetry);")
s = replace_once(s, "const resolveCandidateRuntime = (provider, model, sessionRuntimeOverride) => {", "const resolveCandidateRuntime = (provider, model, sessionRuntimeOverride, isFallbackRetry) => {")
s = replace_once(s, "authProfileId: params.scheduledInference?.runParams.authProfileId ?? selectedAuthProfile.authProfileId,", "authProfileId: params.scheduledInference ? params.scheduledInference.forCandidate(provider, isFallbackRetry).authProfileId : selectedAuthProfile.authProfileId,")
s = replace_once(s, "resolveCandidateRuntime(provider, model, runOptions.agentHarnessRuntimeOverride)", "resolveCandidateRuntime(provider, model, runOptions.agentHarnessRuntimeOverride, runOptions.isFallbackRetry)")
s = replace_once(s, "params.scheduledInference?.assertCandidate(provider, runtime.useCliExecution);", "params.scheduledInference?.assertCandidate(provider, runtime.useCliExecution, runOptions.isFallbackRetry);")
patched[name] = s

name = "model-fallback-runner-DC_EqCLW.mjs"
s = replace_once(originals[name], 'stage: isPrimary ? "initial" : "fallback",', 'stage: isPrimary ? "initial" : "fallback",\n\t\t\t\t\trouteOrigin: candidate.routeOrigin,')
patched[name] = s

name = "run-entry-CXtx3GaL.mjs"
s = replace_once(originals[name], '\t\t\t\t\t\tisFallbackRetry,\n\t\t\t\t\t\tmodelRoutingProvenance:', '\t\t\t\t\t\tisFallbackRetry,\n\t\t\t\t\t\tisConfiguredFallback: runOptions.forceFallbackRetry !== true && options.modelRoutingProvenance.routeOrigin === "configured-fallback",\n\t\t\t\t\t\tmodelRoutingProvenance:')
patched[name] = s

# Only the fallback runner's configured-fallback origin grants cross-provider auth.
for name in ("run-executor.runtime-A8Y7ZF-V.mjs", "agent-runner-run-D5_C48CD.mjs"):
    s = patched[name]
    for old, new in (("runOptions.isFallbackRetry", "runOptions.isConfiguredFallback"),
                     ("params.isFallbackRetry", "params.isConfiguredFallback"),
                     ("sessionRuntimeOverride, isFallbackRetry)", "sessionRuntimeOverride, isConfiguredFallback)"),
                     ("forCandidate(provider, isFallbackRetry)", "forCandidate(provider, isConfiguredFallback)")):
        # Preserve unrelated lifecycle/progress use of isFallbackRetry in the executor.
        if old == "runOptions.isFallbackRetry":
            s = s.replace("assertCandidate(providerOverride, cliExecution, " + old, "assertCandidate(providerOverride, cliExecution, " + new)
            s = s.replace("resolveCliAuthProfile(resolveForwardedProfile, providerOverride, " + old, "resolveCliAuthProfile(resolveForwardedProfile, providerOverride, " + new)
            s = s.replace("forCandidate(providerOverride, " + old, "forCandidate(providerOverride, " + new)
            s = s.replace("resolveCandidateRuntime(provider, model, runOptions.agentHarnessRuntimeOverride, " + old, "resolveCandidateRuntime(provider, model, runOptions.agentHarnessRuntimeOverride, " + new)
            s = s.replace("assertCandidate(provider, runtime.useCliExecution, " + old, "assertCandidate(provider, runtime.useCliExecution, " + new)
        elif old == "params.isFallbackRetry":
            for prefix in ("assertCandidate(params.provider, true, ", "assertCandidate(params.provider, false, ",
                           "forCandidate(params.provider, ", "}) : void 0, params.provider, "):
                s = s.replace(prefix + old, prefix + new)
        else:
            s = s.replace(old, new)
    patched[name] = s

for child in ("originals", "patched"):
    (stage / child).mkdir(parents=True, mode=0o700)
manifest = {}
all_diffs = []
for name, old in originals.items():
    new = patched[name]
    for folder, text in (("originals", old), ("patched", new)):
        out = stage / folder / name
        out.write_text(text)
        os.chmod(out, 0o600)
    manifest[name] = {"original_sha256": expected[name], "patched_sha256": hashlib.sha256(new.encode()).hexdigest()}
    all_diffs.extend(difflib.unified_diff(old.splitlines(True), new.splitlines(True), fromfile="original/" + name, tofile="patched/" + name))
(stage / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
(stage / "runtime.patch").write_text("".join(all_diffs))
os.chmod(stage / "manifest.json", 0o600)
os.chmod(stage / "runtime.patch", 0o600)
print("Staged only:", stage)
for name, hashes in manifest.items():
    print(name, hashes["original_sha256"], "->", hashes["patched_sha256"])

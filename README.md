# SnowRealm Asset Factory v0.2
Local-first asset production workbench for SnowRealm projects. Static Vercel frontend; no account data or asset uploads are sent to Vercel. IndexedDB data belongs to the browser origin/device. Back up with ZIP. This is a working first release, not a finished cloud GPU service.

## Run
Node 22+ and Python 3.10+.
npm install
npm test
npm run build
python worker/server.py
Open http://127.0.0.1:8765. Use the terminal's local token to connect. The web preview can connect to the loopback Worker subject to browser local-network permission. Never expose this HTTP service to the Internet. On phones loopback is the phone itself.

Copy worker/config.example.json to worker/config.local.json and configure absolute paths. Install each official engine in its own environment. No model weights or GPU drivers are installed by this repo.
- TRELLIS.2: follow https://github.com/microsoft/TRELLIS.2; requires compatible CUDA and o_voxel. Adapter uses documented image pipeline and GLB export, target triangle count advisory.
- TRELLIS: https://github.com/microsoft/TRELLIS; separate environment.
- TripoSR: https://github.com/VAST-AI-Research/TripoSR; direct vertex-color GLB output (no broken baked-GLB combination). Use Blender for subsequent conversion/optimization.
- Blender: 4+ executable. GLB/FBX/OBJ import; static decimation only; preserves existing rig/shape keys, doesn't create rig automatically. Open .blend manually, never auto-execute.
- ComfyUI: local server 8188 and API-format workflow JSON. Replace image input with exact "__INPUT_IMAGE__" string, use SaveImage node. Initial adapter returns images.
- Hunyuan: operator-supplied verified executable argv + input path + output path + target polycount. Requires territoryApproved and explicit request confirmation. Not an out-of-box model implementation.
- fal/Meshy: optional paid. Set cloud.allowPaid=true locally; FAL_KEY or MESHY_API_KEY in environment. Install fal-client only for fal. Per-job explicit consent; no automatic retries. Pricing not hard-capped. Rigging returns outputs as separate files where provided. Never commit keys.
- Hugging Face community TRELLIS: anonymous public REST adapter, single image with explicit upload consent. TRELLIS.2 remains listed but disabled until its two-step session API is verified. Mixamo, Rigify and ImageGen remain manual workflows.

## Boundaries
GLB inspector checks header, chunks, resource links, geometry counts and skeleton/animation metadata. It is not the full Khronos validator. Review checkboxes are human attestations. This app cannot guarantee visual quality or commercial rights. No cloud sync, authentication, team permissions, live GPU job verification, or production asset release automation yet.

## Git and deployment
Create a private repository snowrealm-asset-factory in GitHub with a README, then push this source. Do not commit node_modules, dist, .factory-data or worker/config.local.json.
Vercel: Other framework, npm run build, dist output directory. Deploy only workbench code. Production worker must run on a separate protected host.

## V0.2 Free-first gateway (2026-12-02)
Copy the updated config.example.json to config.local.json, retaining your existing absolute local engine paths. Do not commit config.local.json. No token is sent to HF; anonymous ZeroGPU may provide up to 2 GPU minutes subject to shared pool limits, not guaranteed availability. Public Space source and pricing are documented at:
- https://huggingface.co/docs/hub/spaces-zerogpu
- https://huggingface.co/docs/hub/spaces-api-endpoints
- https://huggingface.co/spaces/trellis-community/TRELLIS/blob/main/app.py
- https://huggingface.co/terms-of-service

Choose Free-first routing in the engine center after connecting Worker. One image per job, no confidential inputs; explicit consent required before any free-route upload. The local ledger reserves at most one anonymous HF attempt per UTC date, including preflight failures; this is our limit, not the provider's actual GPU balance. The ledger is single-process local state; do not run multiple workers sharing it. The live Space schema must match before uploading. Only pre-submit rejection, explicit terminal remote failure or completed local process failure permit fallback; ambiguous submissions stop as interrupted. No retries of remote POSTs. Local fallback needs installed GPU models. Public endpoint live generation and GLB retrieval remain unverified. No assurance that a public shared demo is a production SLA.

Tripo v3 is a paid API (https://developers.tripo3d.ai/en/pricing). The adapter is disabled unless cloud.allowPaid is literally true, TRIPO_API_KEY is set, a locally reviewed exact HTTPS output CDN hostname allowlist is configured, and the job explicitly consents to cost. It is never a candidate for free routing. Free web credits do not establish free API credits. No balance check can guarantee the final price. No secrets in browser or repository.

Output provenance is included on imported gateway assets. Model MIT licensing is not proof that every input, dependency and output is cleared for commercial use. A human must record actual rights, visual, runtime and owner review. The Zodiac release button selects approved character GLBs by SR-Z01 through SR-Z12 and exports the existing snowrealm.asset-manifest/1 format. Extract the ZIP into zodiac-grand-prix/src/published-assets/ (manifest.json at that directory root) and run the game's existing catalog checks before merging. Never auto-publish raw generated unrigged models. No game files or production character models are changed by this release.

Tests: npm test; python -m unittest discover -s tests -p test_gateway.py; npm run build. Live inference requires a configured local Worker and external service availability. Do not expose the Worker publicly. Production frontend is static.

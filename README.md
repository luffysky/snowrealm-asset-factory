# SnowRealm Asset Factory v0.1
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
- Hugging Face, Mixamo, Rigify, ImageGen and provider web apps: manual external workflow, then import. Free quota and commercial use are separate questions.

## Boundaries
GLB inspector checks header, chunks, resource links, geometry counts and skeleton/animation metadata. It is not the full Khronos validator. Review checkboxes are human attestations. This app cannot guarantee visual quality or commercial rights. No cloud sync, authentication, team permissions, live GPU job verification, or production asset release automation yet.

## Git and deployment
Create a private repository snowrealm-asset-factory in GitHub with a README, then push this source. Do not commit node_modules, dist, .factory-data or worker/config.local.json.
Vercel: Other framework, npm run build, dist output directory. Deploy only workbench code. Production worker must run on a separate protected host.

# Photo Factory — integrated capability and source intake, 2026-12-29

85 supplied URL entries; 80 distinct URLs, five exact repetitions collapsed. Official page/repository listings screened, with GitHub README fallback for three unavailable pages. This is source intake and prioritization, not a full code, model-license, security or performance audit. 77 of 80 distinct URLs had at least a source listing/body or fallback README; the other three (Wan blog body, vecsmite, X post) remain NOT CHECKED. No new live service, financial spend, credentials, new account, installation on the user's server, or user photos.

| # | Source | Decision |
|---:|---|---|
| 1 | https://github.com/asg017/sqlite-vec | SELECT SQLite vector search for media asset retrieval; isolated install failed; exact lexical/ID lookup remains baseline. |
| 2 | https://github.com/0xPlaygrounds/rig | SELECT Rust LLM adapter candidate, no Cargo toolchain here; do not replace existing queue. |
| 3 | https://github.com/ag-ui-protocol/ag-ui | EXISTING AG-UI event streaming; retain candidate transport contract. |
| 4 | https://github.com/stanfordnlp/dspy | EXISTING DSPy experimental retrieval/optimization; independent eval, not automatic production tuning. |
| 5 | https://github.com/letta-ai/letta | EXISTING Letta stateful agent reference; avoid second memory store. |
| 6 | https://github.com/Comfy-Org/comfy-mcp | SELECT official local Comfy MCP adapter, beta; isolate render-only calls; install failed. |
| 7 | https://github.com/artokun/comfyui-mcp | ALTERNATIVE extensive graph-authoring MCP/control plane; overlapping and larger surface; no auto installers. |
| 8 | https://github.com/Haervwe/comfyui-mcp | ALTERNATIVE MCP adapter; specific features NOT CHECKED beyond repository listing. |
| 9 | https://github.com/open-webui/open-webui | REFERENCE unified chat frontend; Open WebUI branding/license restrictions; no duplicate app. |
| 10 | https://chat.librechat.ai/login | REFERENCE hosted LibreChat login; no login attempted, no private content. |
| 11 | https://github.com/LibreChat-AI/LibreChat | EXISTING LibreChat self-hosted UI reference; not a second factory. |
| 12 | https://github.com/lum3on/comfyui_LLM_Polymath | REFERENCE image/LLM custom node and search; no automatic scraping or external routing. |
| 13 | https://comfy.org/mcp/ | SELECT official MCP local vs cloud documentation; local first, cloud separately opt-in and paid. |
| 14 | https://github.com/open-webui/open-webui/releases | REFERENCE release history for exact version pin, no unreviewed upgrade. |
| 15 | https://github.com/bgreene2/ComfyUI-OpenAI-API | ALTERNATIVE OpenAI-compatible chat completions node; use existing provider router instead. |
| 16 | https://github.com/blueprintcoders/comfyui-rinchat | REFERENCE RinChat's Comfy UI API nodes; overlap with official local adapter. |
| 17 | https://rin.chat/ | REFERENCE creative-writing frontend; no new app/account. |
| 18 | https://github.com/searcc/somni-comfyui | SELECT mobile usability reference: easy/pro controls, gallery and batch previews. |
| 19 | https://github.com/Comfy-Org/ComfyUI/discussions/13932 | REFERENCE Somni discussion, not independent quality proof. |
| 20 | https://github.com/miller-joe/comfyui-mcp | ALTERNATIVE MCP templates, variations, upscaling and ControlNet; no multiple servers. |
| 21 | https://github.com/Comfy-Org/comfy-cloud-mcp | DEFER official cloud MCP; cost/egress/account; no use. |
| 22 | https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite | SELECT video IO/frames adapter candidate; FFmpeg baseline, no new service. |
| 23 | https://github.com/SipherAGI/comfyui-animatediff | EXPERIMENT AnimateDiff node; model/runtime license and speed unverified. |
| 24 | https://github.com/lucasgattas/ComfyUI-Egregora-Frames-Animation-Nodes | EXPERIMENT frame interpolation and animation; compare against FFmpeg baseline. |
| 25 | https://wan.video/blog/wan2.2 | NOT CHECKED blog body unavailable; use upstream Wan2.2 repo below. |
| 26 | https://github.com/Wan-Video/Wan2.2 | SELECT Wan2.2 video model benchmark candidate; compute and model terms separately verified before use. |
| 27 | https://github.com/Lightricks/LTX-2 | SELECT LTX-2 video/audio model research; silent output default, no music or audio generation in this batch. |
| 28 | https://github.com/Tencent-Hunyuan/HunyuanVideo | ALTERNATIVE HunyuanVideo, GPU benchmark not run. |
| 29 | https://github.com/Tencent-Hunyuan/Hunyuan3D-2 | SELECT Hunyuan3D-2 textured 3D asset generation candidate. |
| 30 | https://github.com/microsoft/TRELLIS.2 | SELECT TRELLIS.2 3D generation candidate; GPU/weights needed. |
| 31 | https://github.com/stepfun-ai/Step1X-3D | ALTERNATIVE Step1X-3D, control and texture candidate. |
| 32 | https://github.com/lllyasviel/ic-light | SELECT IC-Light relighting, compare against deterministic exposure baseline. |
| 33 | https://github.com/Fanghua-Yu/SUPIR | SELECT SUPIR restoration benchmark; synthetic detail/hallucination warning; not evidence enhancement. |
| 34 | https://github.com/MeiGen-AI/InfiniteTalk | EXPERIMENT InfiniteTalk longer talking video, authorized/synthetic identities only. |
| 35 | https://github.com/MeiGen-AI/MultiTalk | EXPERIMENT MultiTalk multi-person talking animation; consent/provenance and synthetic-only test. |
| 36 | https://github.com/antgroup/echomimic_v3 | EXPERIMENT EchoMimicV3 motion/portrait animation; synthetic/authorized subjects only. |
| 37 | https://github.com/KlingAIResearch/LivePortrait | EXPERIMENT LivePortrait animation; synthetic/authorized subjects only. |
| 38 | https://github.com/akatz-ai/ComfyUI-Depthflow-Nodes | EXPERIMENT depth-based parallax animation nodes. |
| 39 | https://github.com/Limbicnation/ComfyUIDepthEstimation | ALTERNATIVE depth estimation nodes; compare with Marigold. |
| 40 | https://github.com/Gourieff/ComfyUI-ReActor | DEFER face-swap nodes; no installation or identity-changing defaults; consent and provenance separately reviewed. |
| 41 | https://github.com/kijai/ComfyUI-segment-anything-2 | SELECT SAM2 segmentation masks; compare exact boundaries on synthetic references. |
| 42 | https://huggingface.co/briaai/RMBG-2.0 | SELECT background removal benchmark; weights and commercial-use license separately verify. |
| 43 | https://github.com/zeikar/iki | EXPERIMENT web 2D rigging/layered avatar, source and identity consent. |
| 44 | https://huggingface.co/stepfun-ai/Step1X-Edit | SELECT Step1X-Edit weight card, pin revisions/license, no download. |
| 45 | https://platform.stepfun.ai/docs/en/guides/models/step-image-edit-2 | REFERENCE hosted Step Image Edit 2 API; cost/egress separate and not enabled. |
| 46 | https://github.com/stepfun-ai/Step1X-Edit | SELECT Step1X-Edit editing model, local experiment only. |
| 47 | https://context7.com/scraed/lanpaint | REFERENCE documentation discovery for LanPaint; verify upstream exact revision. |
| 48 | https://github.com/scraed/LanPaint | SELECT LanPaint mask-based inpainting/outpainting; preserve outside-mask pixels where feasible and measure. |
| 49 | https://github.com/joanrod/star-vector | SELECT StarVector vectorization; sanitize generated SVG, no active scripts/external refs. |
| 50 | https://github.com/defilantech/vecsmite | NOT CHECKED source unavailable through web and README connector; no install. |
| 51 | https://github.com/TemryL/ComfyUI-IDM-VTON | EXPERIMENT virtual garment try-on; synthetic/authorized photos and model license. |
| 52 | https://github.com/tryonlabs/opentryon | ALTERNATIVE OpenTryOn API/SDK; cloud/privacy/terms not checked. |
| 53 | https://github.com/Acly/krita-ai-diffusion | SELECT Krita AI Diffusion workflow UX reference, local edit masks; no second editor runtime. |
| 54 | https://github.com/amardeeplakshkar/awesome-ai-image-editing-tools | REFERENCE curated editing tools; connector retrieved README after web error. |
| 55 | https://github.com/ehab-ayman-gharib/ComfyUI-Qwen-Image-2.1-Panorama | EXPERIMENT Qwen 360 panorama node; README retrieved via connector; GPU/model/license claims not independently tested. |
| 56 | https://github.com/Insta360-Research-Team/PanoWorld | SELECT PanoWorld panoramic synthesis candidate; seam and geometric continuity evaluation. |
| 57 | https://github.com/AHEKOT/ComfyUI_HYWorld2 | EXPERIMENT HYWorld2 node listing; detailed capability NOT CHECKED. |
| 58 | https://github.com/tencent/MimicMotion | EXPERIMENT MimicMotion pose-driven motion; synthetic/authorized subjects. |
| 59 | https://github.com/TMElyralab/MusePose | EXPERIMENT MusePose pose-driven image-to-video; compare motion consistency. |
| 60 | https://github.com/RodZill4/material-maker | SELECT Material Maker deterministic procedural textures / PBR workflow reference. |
| 61 | https://github.com/prs-eth/Marigold | SELECT Marigold monocular depth benchmark; relative depth not measured absolute distance. |
| 62 | https://github.com/ATH-MaaS/Pixelle-Video/blob/main/README_EN.md | REFERENCE Pixelle-Video English README; same project below. |
| 63 | https://github.com/ATH-MaaS/Pixelle-Video | REFERENCE Pixelle-Video automation; retain existing factory queue, no automatic publication. |
| 64 | https://github.com/HVision-NKU/StoryDiffusion | EXPERIMENT StoryDiffusion consistency across frames/images, visual evaluation. |
| 65 | https://github.com/brunocpf/spritekiln | SELECT SpriteKiln local game-art pipeline reference, spritesheets and tiles, not existing-game asset recreation. |
| 66 | https://play.google.com/store/apps/details?id=com.lzylabs.pixforge | REFERENCE mobile PixForge app listing; no installation/account. |
| 67 | https://github.com/peroperoaa/PixForge | ALTERNATIVE PixForge repository pipeline, separate from Play app; pixel quantization and postprocessing. |
| 68 | https://github.com/P3droSoares/assetscraft | REFERENCE assetscraft/Tecelume README retrieved via connector; desktop sprite workflow, no additional Claude lane. |
| 69 | https://github.com/amir84ferdos/ComfyUI-ArchAi3d-Qwen | EXPERIMENT ArchAi3d interior design; generated images not measurements. |
| 70 | https://github.com/Rumeasiyan/roomsmith | REFERENCE Roomsmith room design agent; proposed floor plans require measurement validation, no additional Claude lane. |
| 71 | https://github.com/zentrocdot/ComfyUI-Simple_QR_Codes | EXPERIMENT QR code node; decode generated code locally before use, no auto-open URLs. |
| 72 | https://github.com/ru4ls/ComfyUI_Google-Fonts | EXPERIMENT typography/fonts; font licenses, local cache, no automatic downloads. |
| 73 | https://github.com/1038lab/ComfyUI-DeepSeek-OCR | EXPERIMENT DeepSeek-OCR Comfy node; keep legal OCR separate, never route actual legal files to DeepSeek. |
| 74 | https://github.com/alexisrolland/ComfyUI-Blender | SELECT Blender integration reference for 3D asset workflow, sandboxed only. |
| 75 | https://github.com/hacksider/Deep-Live-Cam | DEFER real-time face swap/deepfake; no installation, no unauthorized identity manipulation. |
| 76 | https://github.com/nunchux-ai/nunchaku | SELECT Nunchaku quantization benchmark, CUDA/hardware/model compatibility NOT CHECKED. |
| 77 | https://github.com/city96/ComfyUI-GGUF | SELECT ComfyUI-GGUF quantized models, compare quality not just footprint. |
| 78 | https://github.com/Comfy-Org/awesome-comfy | REFERENCE curated Comfy ecosystem discovery; never auto-install list. |
| 79 | https://github.com/liusida/top-100-comfyui | REFERENCE popularity catalog, stars not security evidence. |
| 80 | https://x.com/KirkDBorne/status/2137440804578693399?P7=Au6LHTBsBtSXFLCnKZw&s=19 | NOT CHECKED X post inaccessible; no claim about subject or content. |

## One factory, new capability
Photo Factory is an optional capability under the existing Software Factory job queue, not a second application, queue or watcher. The previous PhotoCraft editor stays separate and may become a client. Proposed routing: requested job -> existing queue -> asset permissions, original hash, immutable recipe -> sandbox -> deterministic local worker OR reviewed/pinned local Comfy renderer -> verify output -> existing independent release gate. The same policy applies to images, silent video, 3D and game art. No automatically downloading nodes/models, cloud failover, running arbitrary code, external egress, cross-project deduplication, or automatic publishing. No real legal evidence enters the photo path; preserve originals. An AI may propose a recipe, never authorize it.

Priority stack: Pillow for basic raster edits, FFmpeg (existing host tool) for future silent video, official comfy-mcp for a single local renderer, Somni and Krita as GUI/workflow references. SAM2/LanPaint/IC-Light for masks, edit and relighting; Marigold for depth; Wan/LTX-2/Hunyuan for temporal consistency; TRELLIS.2/Hunyuan3D/Step1X-3D for 3D; Material Maker and SpriteKiln for assets. Quantization only after quality/cost baseline. The official local MCP is beta and can target different instances if discovery and job endpoints are not pinned consistently. Explicitly bind both to the same approved renderer. Use read-only discovery and separately approve rendering, not custom nodes/download/install/restart or cloud partner calls. GPU model weights, licensing and hardware capacity NOT CHECKED. Do not send assets to cloud.

## Newly built and actually tested
- `factory/quality/photo_workflow.py`: optional Pillow worker; narrowly accepts noninterlaced 8-bit RGB/RGBA PNG, with simple text metadata only. Input bytes SHA-256 and project expected scope, constrained operations, caps (8 MiB, 4M pixels, 4096 side, eight operations), PNG CRC/chunk checks, crop, resize, rotate, brightness/contrast; output re-decoded and pixel bytes compared, stripped metadata; output hash, pixel hash, dimensions, exact recipe hash and backend version. Source bytes remain unmodified. No file paths or writes, network calls or subprocess; returns bytes and evidence only. No AI image generation or user's image was processed. Existing Pillow native decoder still requires isolated runtime and dependency admission; input authorization, timeout, actual peak memory and native vulnerabilities separately reviewed. Rejects many valid PNG variants by design; JPEG/HEIC/RAW, ICC profiles, color-managed editing, multi-layer/blend and metadata transfer NOT CHECKED. No guarantee of reproducibility across Pillow builds.
- `factory/quality/photo_backend_contract.py`: offline exact SHA-256 pinned synthetic Comfy-style template, approved node classes, cycle and link checks, up to 64 nodes and bounded integer-only changes to explicitly reviewed slots (seed, steps, size, batch). Reject changed templates, unknown classes/slots, invalid links, cyclic graph, oversized request or combined pixel budgets. Output candidate graph never grants execution or release authorization. Trusted template, actual node implementation and model weights must be authenticated separately. Not a complete ComfyUI schema, VRAM budget, scheduler or API adapter. No custom-node execution. No model download.
- 11/11 raster tests pass (including local Pillow 13.0.0 on synthetic RGB/RGBA PNG, actual operations, exact pixel and alpha test, stripping a synthetic private text marker, reproducible bytes in the same environment, invalid CRC/size/compressed input, unsupported operation/extra fields). 8/8 graph tests pass. All 19/19 new tests passed. Whole available unittest discovery: 177 attempted, 174 PASS, 1 FAIL (existing hardcoded Termux Tesseract path), 2 import ERROR (pytest absent). Existing OCR error and release incident #6 remain open; mandatory full pytest and Android performance not checked.
- Existing host Pillow 13.0.0, FFmpeg/ffprobe, ImageMagick and SQLite 3.55.0 observed. No Torch, CUDA GPU tool, Comfy CLI or Rust compiler detected. Official isolated binary-only PyPI install attempts for sqlite-vec and comfy-mcp returned no matching distribution. No new packages installed; no alternate untrusted sources. Existing Pillow used as optional backend; need reviewed version pin and sandbox before activation. Previous architecture baseline intentionally flags the new module and optional PIL dependency; approval does not happen automatically.
- Nothing deployed or merged. Candidate branch only; six previous architecture/dependency files remain unchanged.

## Test and release plan for later capabilities
| Lane | Fail-closed test before acceptance |
|---|---|
| Input and privacy | cross-project asset, missing hash, unexpected path, encrypted/unsupported input; no source upload |
| Image | crop/alpha exactness; outside-mask changes and color drift; metadata and text correctness; independent golden pixels |
| Video | duration/frame rate/frame count and silent track verified with ffprobe; temporal consistency; bounded resource use |
| 3D | parse in isolated worker, file type/dimensions/mesh/texture integrity, no executable content or external URI |
| Avatar | synthetic or authorized source; consent/provenance; no automatic face swap or deceptive identity claims |
| Game assets | exact sprite dimensions, alpha, palette and atlas alignment; original assets only |
| Model | weight hash, license, transitive dependencies and actual hardware; adversarial model/node output; stop on missing proof |
| Delivery | original untouched; output receipt tied to exact reviewed job; independent review and existing release gate |

NEXT: independent review, approved provider-specific schema and model/node inventory, actual approved local renderer on suitable hardware, no new queue. Re-run full factory and real Android test. UNDO: new add-only files on isolated branch; production unchanged.

Independent-policy simulation against the prior saved architecture inventory:
the new source scan returned BLOCK, as expected, with two new modules,
one new internal edge (photo_backend_contract -> stream_replay), and a new
external dependency root (photo_workflow -> PIL). No missing source, new cycle,
or raw size-budget violation. Both new modules also passed syntax compilation.
Do not silently update the trusted baseline to admit this candidate.

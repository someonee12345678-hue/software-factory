# Installation manager — Android preflight and exact release dependency map
2026-12-29 · Planning only. No production change or external release authorization.

## Evidence
- [Phone connectivity receipt #134](https://github.com/someonee12345678-hue/Workflows/issues/134): Android aarch64, interpreter Python 3.14.6, five native Python distributions not seen by interpreter metadata, local service ports listening.
- [Phone package preflight #135](https://github.com/someonee12345678-hue/Workflows/issues/135): local apt cache has Python 3.14.11 package, Pillow 13.0.0 and Cryptography 51.0.1-1 marked installed (interpreter mismatch remains unverified). RPDS 2026.12.2 candidate not installed; dry run proposed one addition and no removals or upgrades. CFFI and Pydantic Core recipes not found in checked local cache. FFmpeg, Tesseract, Rust, clang, libffi, OpenSSL present per package database; actual program-specific compatibility NOT CHECKED. Existing Hermes, bridge, factory and factory_v2 directories present; do not alter.
- [install-2 run](https://github.com/someonee12345678-hue/software-factory/actions/runs/52623679067): kept bundle tested 148/148 twice on Linux x86-64 Python 3.12; artifact digest 0b8b33b99afe3f31bcec6eb3d5c19e746d1797c6d04dd6bedf04e75bcb22e235. Phone installation NOT CHECKED.

## Exact direct metadata dependency edges
Source: METADATA from all 30 wheels inside the kept run artifact. Requirements below are verbatim metadata strings, including optional extras and environment markers. They are not a resolved Android graph: evaluate markers for the actual interpreter, verify available Android artifacts, and produce a closed lock before install. Native wheels from the Linux artifact must not be run on Android.

| Distribution | Version | Wheel portability | Declared requirements (including extras) |
|---|---|---|---|
| annotated-types | 0.9.0 | pure Python | None declared |
| anyio | 4.16.0 | pure Python | exceptiongroup>=1.0.2; python_version < "3.11"; idna>=2.8; typing_extensions>=4.16.0; python_version < "3.15"; trio>=0.32.0; extra == "trio" |
| attrs | 26.1.0 | pure Python | None declared |
| certifi | 2026.11.20 | pure Python | None declared |
| cffi | 2.1.1 | native replacement required | pycparser; implementation_name != "PyPy" |
| click | 8.5.1 | pure Python | None declared |
| cryptography | 51.0.1 | native replacement required | cffi>=2.0.0 ; platform_python_implementation != 'PyPy'; cffi>=2.1.1 ; python_full_version >= '3.15' and platform_python_implementation != 'PyPy'; typing-extensions>=4.13.2 ; python_full_version < '3.11'; bcrypt>=3.1.5 ; extra == 'ssh' |
| h11 | 0.16.0 | pure Python | None declared |
| httpcore | 1.0.9 | pure Python | certifi; h11>=0.16; anyio<5.0,>=4.0; extra == 'asyncio'; h2<5,>=3; extra == 'http2'; socksio==1.*; extra == 'socks'; trio<1.0,>=0.22.0; extra == 'trio' |
| httpx | 0.29.0 | pure Python | anyio; certifi; httpcore==1.*; idna; brotli; (platform_python_implementation == 'CPython') and extra == 'brotli'; brotlicffi; (platform_python_implementation != 'CPython') and extra == 'brotli'; click==8.*; extra == 'cli'; pygments==2.*; extra == 'cli'; rich<15,>=10; extra == 'cli'; h2<5,>=3; extra == 'http2'; socksio==1.*; extra == 'socks'; zstandard>=0.18.0; extra == 'zstd' |
| httpx-sse | 0.4.3 | pure Python | None declared |
| idna | 3.22 | pure Python | ruff >= 0.16.0 ; extra == "all"; mypy >= 1.11.2 ; extra == "all"; ty >= 0.0.37 ; extra == "all"; pytest >= 8.3.2 ; extra == "all"; hypothesis >= 6.141.1 ; extra == "all"; coverage >= 7.10.0 ; extra == "all" |
| jsonschema | 4.26.0 | pure Python | attrs>=22.2.0; jsonschema-specifications>=2023.03.6; referencing>=0.28.4; rpds-py>=0.25.0; fqdn; extra == 'format'; idna; extra == 'format'; isoduration; extra == 'format'; jsonpointer>1.13; extra == 'format'; rfc3339-validator; extra == 'format'; rfc3987; extra == 'format'; uri-template; extra == 'format'; webcolors>=1.11; extra == 'format'; fqdn; extra == 'format-nongpl'; idna; extra == 'format-nongpl'; isoduration; extra == 'format-nongpl'; jsonpointer>1.13; extra == 'format-nongpl'; rfc3339-validator; extra == 'format-nongpl'; rfc3986-validator>0.1.0; extra == 'format-nongpl'; rfc3987-syntax>=1.1.0; extra == 'format-nongpl'; uri-template; extra == 'format-nongpl'; webcolors>=24.6.0; extra == 'format-nongpl' |
| jsonschema-specifications | 2025.9.1 | pure Python | referencing>=0.31.0 |
| mcp | 1.30.0 | pure Python | anyio>=4.5; httpx-sse>=0.4; httpx<1.0.0,>=0.27.1; jsonschema>=4.20.0; pydantic-settings>=2.5.2; pydantic<3.0.0,>=2.11.0; python_version < '3.14'; pydantic<3.0.0,>=2.12.0; python_version >= '3.14'; pyjwt[crypto]>=2.10.1; python-multipart>=0.0.9; pywin32>=310; sys_platform == 'win32' and python_version < '3.14'; pywin32>=311; sys_platform == 'win32' and python_version >= '3.14'; sse-starlette>=1.6.1; starlette>=0.27; python_version < '3.14'; starlette>=0.48.0; python_version >= '3.14'; typing-extensions>=4.9.0; typing-inspection>=0.4.1; uvicorn>=0.31.1; sys_platform != 'emscripten'; python-dotenv>=1.0.0; extra == 'cli'; typer>=0.16.0; extra == 'cli'; rich>=13.9.4; extra == 'rich'; websockets>=15.0.1; extra == 'ws' |
| pillow | 13.0.0 | native replacement required | furo; extra == "docs"; olefile; extra == "docs"; sphinx>=8.2; extra == "docs"; sphinx-autobuild; extra == "docs"; sphinx-copybutton; extra == "docs"; sphinx-inline-tabs; extra == "docs"; sphinxext-opengraph; extra == "docs"; olefile; extra == "fpx"; olefile; extra == "mic"; arro3-compute; extra == "test-arrow"; arro3-core; extra == "test-arrow"; nanoarrow; extra == "test-arrow"; pyarrow; extra == "test-arrow"; coverage>=7.4.2; extra == "tests"; defusedxml; extra == "tests"; markdown2; extra == "tests"; olefile; extra == "tests"; packaging; extra == "tests"; psutil; (sys_platform == "linux" or sys_platform == "darwin") and extra == "tests"; pytest; extra == "tests"; pytest-cov; extra == "tests"; pytest-timeout; extra == "tests"; pytest-xdist; extra == "tests"; setuptools; extra == "tests"; trove-classifiers>=2024.10.12; extra == "tests"; defusedxml; extra == "xmp" |
| pycparser | 3.12 | pure Python | None declared |
| pydantic | 2.14.4 | pure Python | annotated-types>=0.6.0; pydantic-core==2.50.5; typing-extensions>=4.16.0; typing-inspection>=0.4.4; email-validator>=2.0.0; extra == 'email'; tzdata; (platform_system == 'Windows') and extra == 'timezone' |
| pydantic-settings | 2.16.4 | pure Python | pydantic>=2.7.0; python-dotenv>=1.2.2; typing-extensions>=4.0.0; typing-inspection>=0.4.0; boto3>=1.35.0; extra == 'aws-secrets-manager'; boto3>=1.35.0; extra == 'aws-systems-manager'; azure-identity>=1.16.0; extra == 'azure-key-vault'; azure-keyvault-secrets>=4.8.0; extra == 'azure-key-vault'; google-cloud-secret-manager>=2.23.1; extra == 'gcp-secret-manager'; pyyaml>=6.0.1; extra == 'yaml' |
| pydantic_core | 2.50.5 | native replacement required | typing-extensions>=4.16.0 |
| PyJWT | 2.15.1 | pure Python | typing_extensions>=4.0; python_version < "3.11"; cryptography>=3.4.0; extra == "crypto" |
| python-dotenv | 1.2.5 | pure Python | click>=5.0; extra == "cli" |
| python-multipart | 0.0.37 | pure Python | None declared |
| referencing | 0.37.0 | pure Python | attrs>=22.2.0; rpds-py>=0.7.0; typing-extensions>=4.4.0; python_version < '3.13' |
| rpds-py | 2026.12.2 | native replacement required | None declared |
| sse-starlette | 5.0.0 | pure Python | starlette>=0.49.1; anyio>=4.7.0; uvicorn>=0.34.0; extra == "examples"; fastapi>=0.115.12; extra == "examples"; pydantic>=2; extra == "examples"; sqlalchemy[asyncio]>=2.0.41; extra == "examples-db"; aiosqlite>=0.21.0; extra == "examples-db"; uvicorn>=0.34.0; extra == "uvicorn"; granian>=2.3.1; extra == "granian"; daphne>=4.2.0; extra == "daphne" |
| starlette | 1.11.2 | pure Python | anyio<5,>=4.0.0; typing-extensions>=4.10.0; python_version < '3.13'; httpx2>=2.0.0; extra == 'full'; httpx<0.29.0,>=0.27.0; extra == 'full'; itsdangerous; extra == 'full'; jinja2; extra == 'full'; opentelemetry-api; extra == 'full'; python-multipart>=0.0.18; extra == 'full'; pyyaml; extra == 'full' |
| typing-inspection | 0.4.5 | pure Python | typing-extensions>=4.15.0 |
| typing_extensions | 4.16.0 | pure Python | None declared |
| uvicorn | 0.58.0 | pure Python | click>=7.0; h11>=0.8; httptools>=0.8.0; extra == 'standard'; python-dotenv>=0.13; extra == 'standard'; pyyaml>=5.1; extra == 'standard'; uvloop>=0.15.1; (sys_platform != 'win32' and (sys_platform != 'cygwin' and platform_python_implementation != 'PyPy')) and extra == 'standard'; watchfiles>=0.20; extra == 'standard'; websockets>=13.0; extra == 'standard' |

## Lifecycle
Inventory → resolve exact graph for platform → verify artifact hashes/licences/advisories → simulate shared effects → stage in unique isolated environment → run candidate and protected-program health tests → independent approval → activate or discard candidate. Unknown evidence blocks shared changes. A plan is not execution authorization. Preserve the existing one queue and protected files.

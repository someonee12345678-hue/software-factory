# The shelf: what the factory has

One page, so nobody has to read the long queue (issue #7). Made 31 December 2026 from the release records and run receipts.
**Nothing here is live.** "Loads" means it installs offline and opens without an error, twice. It doesn't mean it does its job well.

| Tool | Version | For | Tested how | Permanent copy |
|---|---|---|---|---|
| Factory bundle | install-2 | The factory itself | Full test suite | Yes, release install-2 |
| z3-solver | 5.5.0.0 | Checks logic and rules for contradictions | Solves a small puzzle | Yes |
| lightrag-hku | 1.5.8 r2 | Search over linked documents | Loads | Yes |
| langextract | 1.7.3 | Pulls facts out of text, with the place they came from | Loads | Yes |
| langgraph | 1.3.6 | Runs steps in a fixed order, and picks up after a stop | Loads | Yes |
| langchain-protocol | 0.0.22 | Shared message format for LangChain tools | Loads | Yes |
| hypothesis | 6.179.0 | Finds bugs by trying odd input | Loads | Yes |
| gepa | 0.1.4 | Improves prompts against a test set | Loads | Yes |
| prompty | 2.2.0 | Keeps prompts in files | Loads | Yes |
| json-repair | 0.63.3 | Fixes broken JSON from a bot | Loads | Yes |
| jsonschema | 4.26.0 | Checks that JSON has the right shape | Loads | Yes |
| jsonref | 1.1.0 | Follows links inside JSON | Loads | Yes |
| lark | 1.3.1 | Reads text by grammar rules | Loads | Yes |
| doclang | 0.11.0 | Checks document markup | Loads | Yes |
| latex2mathml | 3.81.1 | Turns LaTeX maths into web maths | Loads | Yes |
| yara-python | 4.5.4 | Looks for known bad patterns in files | Loads | Yes |
| Godot | 4.8 | Game engine | Its own admission test | **No. Gone on 2 January 2027**, can be fetched again from Godot |
| OPA | 1.23.3 | Decides yes or no from written policy | Policy checks | **No. Gone on 30 January 2027** |
| uv | 0.13.15 | Installs Python tools fast | Smoke test | **No. Gone on 29 January 2027** |
| tenacity | 9.2.1 | Tries again after a failure | Smoke test | **No. Gone on 29 January 2027** |
| sqlite-vec | 0.1.9 | Search by meaning inside SQLite | Smoke test | **No. Gone on 29 January 2027** |
| pipdeptree | 2.34.0 | Shows what a tool depends on | Smoke test | **No. Gone on 29 January 2027** |
| reporters-db | 3.2.70 | Names of court reporters, for citations | Smoke test | **No. Gone on 29 January 2027** |
| fountain-py | 0.3.0 | Reads screenplay files | Smoke test | **No. Gone on 29 January 2027** |

The OPA and first-batch copies in a ChatGPT library are reported in issue #7. Not checked here.

## Stopped
| Tool | Why |
|---|---|
| lightrag-hku 1.5.8 | A security hole in one of its parts. Replaced by r2 |
| dspy 3.5.1 | Blocked in run 52889309500 |

## When something changes
Add or change one row in the same pull request that adds the tool.

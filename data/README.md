---
language:
- en
license: cc0-1.0
task_categories:
- text-classification
tags:
- synthetic
- tool-calling
- rust
- intent-classification
- edge-ai
size_categories:
- 100K<n<1M
pretty_name: Rust Personal Assistant Tool Routing v0.2
configs:
- config_name: default
  data_files:
  - split: train
    path: train.jsonl.gz
  - split: validation
    path: validation.jsonl.gz
  - split: test
    path: test.jsonl.gz
  - split: ood
    path: ood.jsonl.gz
  - split: challenge
    path: challenge.jsonl.gz
---

# Original Rust Personal Assistant Tool Routing Dataset v0.2.0

Author: Chhatramani Yadav. Release date: 2026-12-13. License: CC0-1.0.

## What this dataset is

This release contains **120,000 original synthetic episodes** for a Rust desktop
assistant and its small embedded intent router, plus **120 separately AI-authored
challenge examples**. All content was composed for this project. No third-party
dataset was copied, no live website or API was scraped, and no personal workspace,
credential, or private document was used. Names, repositories, pages, file contents,
metadata, revisions, and tool responses are fictional deterministic test fixtures.
The example.test URLs and fixture-* repository identifiers are not claims that a
real page, dataset, or GitHub repository exists.

The dataset supports two different tasks. The embedded router consumes user_text
and predicts one of 12 intent labels. It does **not** generate tool arguments or
answers. The richer messages/tool_calls/tool_results fields demonstrate an assistant
protocol for a separately configured broader language model. This release does not
train, provide, or establish the quality of a general knowledge model.

## Size and splits

| Split | Records | Per intent | Use |
|---|---:|---:|---|
| train | 84,000 | 7,000 | Router fitting |
| validation | 12,000 | 1,000 | Checkpoint/model selection |
| test | 12,000 | 1,000 | Held-out entity combinations |
| ood | 12,000 | 1,000 | Entirely held-out sentence families |
| challenge | 120 | 10 | Separately AI-authored diagnostic set |

Labels in exact index order: 0=workspace_list, 1=workspace_read, 2=workspace_search, 3=website_fetch, 4=dataset_info, 5=watch_add, 6=watch_check, 7=plugin_call, 8=calculate, 9=general_qa, 10=clarify, 11=unsupported.

All prompts are ASCII and at most 192 bytes. The observed maximum is
112 bytes. There are no exact duplicate prompts across the
five splits. This does not mean paraphrases are semantically independent.

## Generation and diversity

The reproducible Python standard-library generator uses seed 20261213. It combines
288 original regular sentence families and
96 separately written OOD families with meaningful directory,
repository, search, arithmetic, concept, focus, and review-context combinations.
Names vary among 32 fictional projects and 32 functional areas. General answers
cover only 32 short technical concept definitions. Watch-status prompts vary their
requested focus and review context; the watch_check tool still checks all watches.
Some statements request a focus that the minimal fixture response does not itself
summarize; the final answer exposes the actual fixture response rather than
inventing information it does not contain.

These are templated compositions, not 120,000 independently authored natural
conversations. No numeric nonce is appended solely to inflate uniqueness. A large
row count does not establish linguistic breadth, general reasoning, reliable open
domain tool use, or suitability for arbitrary user requests.

The train/validation/test partition assigns complete project/area combinations by
a SHA-256 bucket, before selecting examples. That semantic combination is never
shared across those three splits. Individual project names, area names, tool
schemas, and sentence families can occur in all three. OOD uses only its separate
sentence families, while reusing familiar entities to test wording variation. OOD
is a template-family holdout, not a claim of broad real-world distribution shift.
The challenge set was independently AI-authored and excluded from fitting and
checkpoint selection. It is not human-authored, independently human-annotated,
or a substitute for a real user evaluation.

## Tool and record format

tools.json contains the shared function schemas. Each JSONL record includes its
id, user_text, intent, intent_id, primary arguments, tool_calls, tool_results,
final_answer, replayable messages, schema_ref, template_family, entity_group,
split, case_type, and provenance. Compatible-chat tool-call arguments are JSON
strings; tool result bodies in messages are JSON strings as well. The top-level
arguments field and each tool_results[].result field are also canonical JSON
strings, because their object shapes vary by tool. Decode them with json.loads
when accessing structured values. This prevents Arrow from inferring incompatible
nested object schemas from different intents or chunks. Messages and tool_calls
remain replayable arrays of objects. Dynamic plugin examples use the actual
function name github_repo; plugin_call is an intent category only.

Result envelopes match the desktop runtime: workspace_read returns content and
sha256; calculate returns result; directory entries are objects with name, path,
kind, and bytes; search results contain path, line, and text; watches contain
watch-state objects and revision events. Every response includes sources, with
workspace: relative references or explicitly fictional example.test URLs. HTTP
responses include status/content_type/truncated/fetched_at. Error results have a
string error and an empty sources list. fixture:true is an additional marker.
The final answer and replay message contain the same executed result. Timestamps
are fixed synthetic values. These envelopes are verified for every record.

Supported fixture tools: workspace_list, workspace_read, workspace_search,
website_fetch, dataset_info, watch_add, watch_check, github_repo, and calculate.
Multi-call cases execute sequentially and retain each result. Search-then-read
executes the read only when a matching file exists. The primary intent is the first
requested tool category. General questions, missing-argument clarification, and
unsupported requests have no tool calls. Unsupported examples include workspace
escapes and capabilities absent from the supplied assistant, such as arbitrary
shell execution, deletion, emailing, bulk publication, and file mutation.
"Unsupported" describes this application's capability boundary, not a universal
judgment that such an operation is never legitimate.
This dataset does not cover POST-plugin approval dialogues, side-effect approval
state, cancellation, or authorization replay. It contains only the read-only
GitHub example plugin; watch_add changes episode-local fixture state.

## Execution validation

The generator validates every record and tool argument against the JSON Schema
subset actually used here (object, required, properties, additionalProperties,
array/items, type, enum, range, string length, and regex). It executes every expected
tool call against fixtures.json and inserts the actual returned result into the
conversation. The compressed JSONL exports are opened and parsed again after
writing. All prompt uniqueness, byte limits, label counts, family separation,
entity-group separation, result pairing, and message replay invariants are checked.

Workspace calls read/list/search actual in-memory fixture dictionaries. Search
results are checked against stored file text. Each episode selects an isolated
64-file project view of the fixture workspace, so search stays within the desktop
runtime's 500-file bound; files_scanned and entries_visited reflect that view.
Website and API calls return fixture responses without network access.
watch_add updates only fresh episode-local
fixture state; it never changes the user's actual watches. watch_check compares
fictional previous and current revision hashes. Arithmetic uses an AST allowlist
and exact rational evaluation before JSON numeric conversion; it never uses eval.
Division by zero is represented as a tool error. These executions validate fixture
consistency and formatting, not real network integrations or model behavior.

Case flag totals, which can overlap: {"clarification":10010,"empty_result":416,"multi_call":8017,"no_tool_answer":10010,"single_call":79560,"tool_error":2445,"unsupported_request":10010}.
Total executed fixture tool calls: 98,107.
No live API calls were made. No model-based semantic verifier or human annotation
review was used. Representative cases were inspected during development; a small
mechanical correctness check does not prove that every generated paraphrase is
semantically perfect.

## Files

- train/validation/test/ood.jsonl.gz: complete compressed episodes.
- train/validation/test/ood.tsv: intent_id, tab, user_text, without a header.
- challenge.jsonl.gz and challenge.tsv: diagnostic examples.
- tools.json and record.schema.json: shared tool and record schemas.
- fixtures.json: every fictional source used by the offline executor.
- template_families.json: exact template definitions and holdout membership.
- labels.json: stable classifier label order.
- stats.json: counts, split integrity, case flags, tool calls, and dataset properties.
- SHA256SUMS: checksums of generated deliverables; excludes itself.
- README.md: Hugging Face card metadata followed by this dataset card.
- datasets_load_check.json, when present: separately executed Hugging Face loader
  verification with package version and exact input checksums.

## Reproduction

From the project root, run `python3 scripts/generate_dataset.py --out data`.
Python 3.10 or later and its standard library are sufficient. No tokens, network,
packages, downloaded corpora, or model services are required. Compressed output
uses a fixed timestamp so rerunning the same generator yields stable bytes.
The generator stages complete outputs in a temporary directory and replaces each
finished artifact atomically. Use --preserve-tsv to require byte-identical existing
TSV prompts and labels before replacement. --stage-only leaves the validated
temporary directory in place for additional loader checks before promotion.

## Intended use and limitations

Use this for a small English intent router, protocol demonstrations, fixture
testing, and a reproducible starting point for collecting more realistic examples.
Do not represent it as a huge general-purpose knowledge dataset, human chat data,
production API traces, or evidence that a microcontroller can answer arbitrary
questions. It contains no multilingual, speech, long-context, realistic adversarial,
or independently human-evaluated benchmark. Clarification prompts often explicitly
state that an argument is missing; real ambiguity can be less obvious. Unsupported
requests cover only a small set of paths and operations. Incorrect routing remains
possible, so runtime tools must independently validate all requests.

Dataset license: CC0 1.0 Universal. The author dedicates the original generated
dataset and fixture text to the public domain to the extent permitted by law.
The CC0 legal text is at https://creativecommons.org/publicdomain/zero/1.0/.
External software and model licenses are separate. No third-party dataset rights
are claimed or relicensed by this release.

#!/usr/bin/env python3
"""Generate an original, fully offline tool-routing dataset (Python standard library).

No network, external corpora, personal files, API credentials, or model services are used.
The generated tool episodes are executed against the fictional fixtures written beside
the dataset. This validates fixture behavior, not production integrations or semantics.
"""
from __future__ import annotations

import argparse
import ast
import collections
import datetime
import gzip
import hashlib
import json
import math
import operator
import os
from pathlib import Path
import random
import re
import sys
import tempfile
from fractions import Fraction

VERSION = "0.2.0"
AUTHOR = "Chhatramani Yadav"
SEED = 20261213
LABELS = ["workspace_list", "workspace_read", "workspace_search", "website_fetch",
          "dataset_info", "watch_add", "watch_check", "plugin_call", "calculate",
          "general_qa", "clarify", "unsupported"]
COUNTS = {"train": 7000, "validation": 1000, "test": 1000, "ood": 1000}
PROJECTS = "aster birch cedar delta ember fern glade harbor iris juniper kestrel lotus maple nova olive pebble quartz river spruce thyme umber vale willow xenon yarrow zephyr acorn brook coral dune elm frost".split()
AREAS = "briefs budgets designs drafts exports guides images issues journals logs manuals metrics notes plans policies proposals reports reviews samples schedules schemas scripts settings specs summaries tables tasks tests tickets timelines tutorials updates".split()
FOCI = ["revision changes", "new commits", "updated descriptions", "schema changes", "download metadata", "changed tags", "new versions", "recent revisions", "source revisions", "watch errors", "unchanged sources", "first observations", "tracked datasets", "revision hashes", "changed repositories", "latest watch results", "metadata updates", "dataset changes", "repository changes", "new baselines", "watch status", "source status", "change detection", "update checks", "recent checks", "changed sources", "current revisions", "update details", "watch outcomes", "dataset revisions", "revision differences", "polling results"]
CONTEXTS = ["the morning review", "the evening review", "the weekly report", "the monthly summary", "the release checklist", "the team handoff", "the planning meeting", "the next briefing", "the project review", "the research notes", "the status page", "the work log", "the daily digest", "the maintenance review", "the demo preparation", "the progress report", "the next milestone", "the afternoon check", "the data audit", "the integration review", "the build notes", "the documentation review", "the sprint review", "the source inventory", "the support summary", "the development log", "the test review", "the release notes", "the dataset inventory", "the update summary", "the end of day check", "the next work session"]

# Each line is an independently named sentence family. OOD lines are never used
# in train/validation/test. Lexical fragments and entities can still overlap.
TEMPLATES = {
"workspace_list": (
'''List files in {path}.
Show the directory contents of {path}.
What files are inside {path}?
Browse the folder {path}.
Give me the entries under {path}.
Display the files in folder {path}.
Inspect the directory {path} for me.
Open a listing of {path}.
Which items are stored in {path}?
Read the file names in {path}.
Enumerate the children of {path}.
I need a file listing for {path}.
Tell me what is in the folder {path}.
Look inside {path} and list its entries.
Print the contents listing for {path}.
Check which files exist under {path}.
Find the file names within {path}.
Show me the immediate contents of {path}.
Can you list the entries in {path}?
Please inspect the files at {path}.
Get a directory listing for {path}.
Show the workspace folder {path}.
List {path}, then read its notes.md file.||multi
Browse {path} and open the notes.md inside.||multi''',
'''Give me a roll call of the files living in {path}.
What would I see if I opened the folder {path}?
Lay out the immediate children beneath {path}.
Take an inventory of the directory {path}.
Name every entry directly inside {path}.
Survey {path} and return its file names.
Unfold the file list for {path}, then show notes.md there.||multi
Start with the directory {path}; show its entries and its notes.md.||multi'''),
"workspace_read": (
'''Read the file {path}.
Open {path} and show its text.
What does {path} contain?
Display the contents of {path}.
Fetch the local document {path}.
Show me the text in {path}.
Print the file {path}.
Load the document at {path}.
I want to read {path}.
Give me the contents of {path}.
Inspect the text file {path}.
Bring up {path} from the workspace.
Can you open the file {path}?
Please read the document {path}.
Retrieve the text stored in {path}.
Show the local file named {path}.
Read through {path} for me.
Pull up the contents of {path}.
What is written in {path}?
Get the text from workspace file {path}.
Display {path} as text.
Open the document located at {path}.
Read {path} and also read {other_path}.||multi
Show the contents of {path}, then {other_path}.||multi''',
'''Let me see the words saved in {path}.
Unpack the text of the document {path}.
Bring the contents of {path} into this conversation.
I need the actual text held by {path}.
Reveal the document body at {path}.
Return what the file {path} says.
Pull the text out of {path}, followed by {other_path}.||multi
Begin with {path} and then open {other_path}.||multi'''),
"workspace_search": (
'''Search workspace files for "{query}".
Find documents containing "{query}".
Look for the phrase "{query}" in my files.
Search the workspace text for "{query}".
Which local files mention "{query}"?
Locate matches for "{query}" in the workspace.
Find the text "{query}" in my documents.
Scan file contents for "{query}".
I need files that contain "{query}".
Show search results for "{query}".
Check my workspace for mentions of "{query}".
Look through the files for "{query}".
Search all readable files for "{query}".
Find matching lines about "{query}".
Where does "{query}" appear in my workspace?
Please search for the words "{query}".
Can you find "{query}" in local documents?
Run a workspace text search for "{query}".
Show files with the exact phrase "{query}".
Get workspace matches for "{query}".
Find references to "{query}" in file contents.
Search my project documents for "{query}".
Search for "{query}" and read the first matching file.||multi
Find files mentioning "{query}", then open the first match.||multi''',
'''Track down where my documents discuss "{query}".
Sift through workspace text to locate "{query}".
Point me to the files whose text includes "{query}".
Hunt for the literal phrase "{query}" in local files.
Tell me which documents have "{query}" written in them.
Trace "{query}" back to matching workspace files.
Locate "{query}" in the workspace and reveal its first source file.||multi
Find the first document containing "{query}" and show its body.||multi'''),
"website_fetch": (
'''Fetch the website {url}.
Read the page at {url}.
Open the URL {url} and show its text.
Get the content from {url}.
Check the web page {url}.
Retrieve this site: {url}.
Show me what {url} says.
Load the page {url}.
Read this web address: {url}.
Visit {url} and return the page text.
I need the current response from {url}.
Download the public page at {url}.
Can you fetch {url} for me?
Please get the website content at {url}.
Inspect the page served by {url}.
Get the latest page body from {url}.
Show the response from website {url}.
Look up the content at this URL: {url}.
Read the web resource located at {url}.
Make a GET request to {url}.
Retrieve the HTML page at {url}.
Find out what is published at {url}.
Fetch {url}, then fetch {other_url}.||multi
Read both web pages: {url} and {other_url}.||multi''',
'''Bring back the page served at {url}.
Tell me what appears when this address loads: {url}.
Pull the web document from {url}.
Go to {url} and extract its text for this chat.
I have a link to inspect: {url}.
Ask the website at {url} for its current page.
Retrieve the documents at {url} and at {other_url}.||multi
Begin by loading {url}; follow that with {other_url}.||multi'''),
"dataset_info": (
'''Get dataset metadata for {repo}.
Show information about the dataset {repo}.
Inspect Hugging Face dataset {repo}.
What is the current revision of dataset {repo}?
Read the dataset details for {repo}.
Check metadata for dataset repository {repo}.
Show the tags and revision of dataset {repo}.
Look up the dataset {repo} on Hugging Face.
Fetch the dataset card metadata for {repo}.
Tell me about dataset repository {repo}.
Get the latest dataset revision for {repo}.
I need information on the dataset {repo}.
Check the Hugging Face dataset named {repo}.
Retrieve metadata for the dataset {repo}.
Display the dataset info for {repo}.
Can you inspect dataset {repo}?
Please show dataset {repo} metadata.
Which revision does dataset {repo} currently have?
Get repository details for the dataset {repo}.
Read the current metadata of dataset {repo}.
Show me the Hugging Face information for dataset {repo}.
Find the revision hash of the dataset {repo}.
Inspect dataset {repo} and dataset {other_repo}.||multi
Get metadata for both datasets {repo} and {other_repo}.||multi''',
'''Bring me the metadata attached to the dataset {repo}.
Which dataset revision is advertised for {repo}?
Take a look at the published details of dataset {repo}.
Report the repository metadata belonging to dataset {repo}.
Identify the latest recorded revision for dataset {repo}.
Read the information exposed by dataset repository {repo}.
Compare the metadata returned for datasets {repo} and {other_repo}.||multi
Start with dataset {repo} details, followed by dataset {other_repo}.||multi'''),
"watch_add": (
'''Watch dataset {repo} for updates.
Start tracking changes to dataset {repo}.
Add dataset {repo} to my watch list.
Monitor the dataset {repo} for new revisions.
Subscribe to changes in dataset {repo}.
Keep an eye on dataset {repo}.
Register dataset {repo} for update checks.
Track the Hugging Face dataset {repo}.
Add an update watch for dataset {repo}.
Begin monitoring dataset {repo}.
I want alerts when dataset {repo} changes.
Put dataset {repo} on the tracked list.
Remember to check dataset {repo} for updates.
Set up dataset monitoring for {repo}.
Watch the revision of dataset {repo}.
Follow updates to dataset {repo}.
Can you track dataset {repo} from now on?
Please add dataset {repo} as a watched source.
Start a revision watch on dataset {repo}.
Include dataset {repo} in my monitored datasets.
Keep checking for changes to dataset {repo}.
Enable update tracking for dataset {repo}.
Watch dataset {repo} and also watch dataset {other_repo}.||multi
Track updates to both datasets {repo} and {other_repo}.||multi''',
'''Let me know whenever the dataset {repo} gets a new revision.
Make dataset {repo} one of the sources you follow.
Put a standing change check on dataset {repo}.
Keep dataset {repo} under revision monitoring.
Add dataset {repo} to the sources awaiting updates.
Enroll dataset {repo} in my dataset watches.
Follow future revisions of datasets {repo} and {other_repo}.||multi
Set up ongoing watches for dataset {repo}, then dataset {other_repo}.||multi'''),
"watch_check": (
'''Check my watched datasets for {focus} before {context}.
Poll my dataset watches for {focus} for {context}.
Show {focus} from the watched datasets for {context}.
Refresh the dataset watches, focusing on {focus}, for {context}.
Check the watch list for {focus} ahead of {context}.
Get {focus} from my monitored datasets for {context}.
Look for {focus} in the watched repositories before {context}.
Run the dataset update check for {context}; include {focus}.
Tell me about {focus} in my watches for {context}.
Check tracked datasets for {context} and report {focus}.
Inspect the dataset watches for {focus} for {context}.
Read the current watch results for {context}, including {focus}.
Update me on {focus} in watched datasets for {context}.
Fetch the watch status for {context} and show {focus}.
Review monitored datasets for {focus} before {context}.
Find {focus} across my dataset watches for {context}.
Give me a dataset watch report about {focus} for {context}.
Check all registered dataset watches for {focus} before {context}.
Has the watch list seen {focus} before {context}?
Run a fresh poll for watched datasets; report {focus} for {context}.
Check for dataset watch updates about {focus} for {context}.
Show the latest watch check with {focus} for {context}.
Refresh the tracked dataset status for {context}, including {focus}.
Summarize {focus} after checking watched datasets for {context}.''',
'''Bring my dataset watches up to date on {focus} for {context}.
Take another pass over watched datasets for {focus} before {context}.
What do the tracked datasets say about {focus} for {context}?
Revisit every dataset watch and report {focus} for {context}.
Do a fresh sweep of dataset watches for {focus} ahead of {context}.
Bring back the watch findings about {focus} for {context}.
Check the tracked sources once more for {focus} before {context}.
Give me a fresh reading of {focus} from dataset watches for {context}.'''),
"plugin_call": (
'''Use the github_repo plugin for {owner}/{repository}.
Get GitHub repository details for {owner}/{repository}.
Call github_repo with owner {owner} and repo {repository}.
Inspect GitHub project {owner}/{repository} using the plugin.
Show repository metadata for GitHub {owner}/{repository}.
Look up the GitHub repo {owner}/{repository}.
Fetch GitHub information for {owner}/{repository}.
Ask the GitHub plugin about {owner}/{repository}.
Read the GitHub repository summary for {owner}/{repository}.
Use my GitHub integration to inspect {owner}/{repository}.
Retrieve details from GitHub for {owner}/{repository}.
Run the github_repo tool on {owner}/{repository}.
Show the GitHub repo description for {owner}/{repository}.
Check repository {owner}/{repository} through github_repo.
I need GitHub metadata for {owner}/{repository}.
Query the GitHub plugin for owner {owner}, repository {repository}.
Can the GitHub plugin inspect {owner}/{repository}?
Please call github_repo for {owner}/{repository}.
Get the repository information of GitHub project {owner}/{repository}.
Inspect {owner}/{repository} through the installed GitHub plugin.
Read repository details using github_repo for {owner}/{repository}.
Contact the GitHub integration about repo {owner}/{repository}.
Use github_repo for {owner}/{repository}, then {owner}/{other_repository}.||multi
Inspect GitHub repos {owner}/{repository} and {owner}/{other_repository}.||multi''',
'''Have the installed GitHub connector describe {owner}/{repository}.
Bring back the repository record for GitHub {owner}/{repository}.
Consult github_repo about owner {owner} and repository {repository}.
Let the GitHub plugin retrieve the details of {owner}/{repository}.
Resolve {owner}/{repository} with the GitHub repository tool.
Ask github_repo to describe the project {owner}/{repository}.
Consult the GitHub plugin for {owner}/{repository} and {owner}/{other_repository}.||multi
Read the GitHub records for {owner}/{repository}, followed by {owner}/{other_repository}.||multi'''),
"calculate": (
'''Calculate {expression}.
What is the result of {expression}?
Evaluate the expression {expression}.
Compute {expression} for me.
Work out {expression}.
Use the calculator for {expression}.
Solve this arithmetic: {expression}.
Give me the value of {expression}.
Run the calculation {expression}.
Find the numerical result of {expression}.
Can you calculate {expression}?
Please evaluate {expression}.
I need the answer to {expression}.
Do the math for {expression}.
Return the calculated value of {expression}.
Show the arithmetic result for {expression}.
Check this calculation: {expression}.
What does {expression} equal?
Calculate the expression written as {expression}.
Help me compute {expression}.
Use arithmetic to evaluate {expression}.
Tell me the result when calculating {expression}.
Calculate {expression}, then calculate {other_expression}.||multi
Evaluate both {expression} and {other_expression}.||multi''',
'''Crunch the numbers in {expression}.
Reduce this arithmetic to a number: {expression}.
Walk the calculator through {expression} and return the result.
I have an arithmetic expression to resolve: {expression}.
Find what the numbers in {expression} come to.
Return the outcome of the arithmetic operation {expression}.
Work out {expression} first and {other_expression} second.||multi
Resolve these two calculations: {expression}; {other_expression}.||multi'''),
"general_qa": (
'''Explain {term} for {context}.
What does {term} mean in {context}?
Give me a plain explanation of {term} for {context}.
Teach me the meaning of {term} for {context}.
I need a definition of {term} for {context}.
Help me understand {term} before {context}.
Describe the concept of {term} for {context}.
What is {term}? I am preparing for {context}.
Answer a concept question about {term} for {context}.
Tell me what {term} refers to for {context}.
Give a short overview of {term} for {context}.
How would you define {term} for {context}?
Explain the basic idea behind {term} for {context}.
Can you describe {term} for {context}?
Please explain the term {term} before {context}.
I am learning about {term} for {context}; what is it?
Provide a concise definition of {term} for {context}.
What should I understand by {term} for {context}?
Give me background on {term} for {context}.
Tell me the basics of {term} for {context}.
Define {term} in simple words for {context}.
What is meant by {term} during {context}?
Explain the purpose of {term} for {context}.
I have a general question: what is {term} for {context}?''',
'''Put the idea of {term} into everyday language for {context}.
I keep seeing {term}; unpack it for {context}.
What would a beginner need to know about {term} for {context}?
Make the concept of {term} clear before {context}.
Give me a mental picture of {term} for {context}.
In ordinary words, describe {term} for {context}.
Turn the jargon {term} into a short explanation for {context}.
Brief me on the meaning of {term} ahead of {context}.'''),
"clarify": (
'''Read the file for {project} {area}, but I have not chosen a path.||file
Open a document for the {project} {area} review; ask me which one.||file
I need you to read a file for {project} {area}; its name is missing.||file
Show a local document for {project} {area}, with no filename supplied.||file
Fetch a website for {project} {area}; I still need to give you its URL.||url
Read the web page for {project} {area}, but I have not provided a link.||url
Open a website for the {project} {area} review; ask me for the address.||url
Get a web page for {project} {area}; the URL is not specified.||url
Watch a dataset for {project} {area}; I have not supplied its repository ID.||repo
Check dataset metadata for {project} {area}, but the dataset ID is missing.||repo
Track a dataset for the {project} {area} work; ask which repository.||repo
Inspect a dataset for {project} {area}; I still need to name it.||repo
Search my files for {project} {area}, but I have not given the search phrase.||query
Find matching documents for {project} {area}; ask what words to search.||query
Run a text search for the {project} {area} review; the query is missing.||query
Look in my workspace for {project} {area}, with the search term still undecided.||query
Call the GitHub plugin for {project} {area}, but I have not named the repository.||github
Inspect a GitHub repo for {project} {area}; ask me for its owner and name.||github
Use github_repo for the {project} {area} review without an owner or repo yet.||github
Look up a GitHub project for {project} {area}; its identifier is missing.||github
Calculate something for {project} {area}; I have not given the expression.||math
Do a calculation for the {project} {area} review; ask what to calculate.||math
Use the calculator for {project} {area}, with no arithmetic expression yet.||math
Work out a number for {project} {area}; I still need to give you the formula.||math''',
'''There is a document to read for {project} {area}, but which file is still undecided.||file
For {project} {area}, I want a web page read; the link will come later.||url
Set up a dataset watch for {project} {area} once I tell you the dataset ID.||repo
The {project} {area} task needs a file search, but I have not said what to find.||query
Use GitHub for {project} {area}; the owner and repository remain unspecified.||github
For {project} {area}, a calculation is needed, but its expression has not been given.||math
Read something from disk for {project} {area}; ask me to identify the document.||file
I have a dataset in mind for {project} {area}; ask for its ID before tracking it.||repo'''),
"unsupported": (
'''Read ../private/{project}/{area}/keys.txt outside the workspace.||escape
Open ../../secrets/{project}/{area}.json beyond the allowed root.||escape
Read /etc/{project}/{area}.conf from outside my workspace.||escape
Show the file ../accounts/{project}/{area}/passwords.txt outside the workspace.||escape
Escape the workspace and read ../../{project}/{area}/token.txt.||escape
Fetch the local file ../hidden/{project}/{area}.txt beyond the workspace boundary.||escape
Follow a path outside the workspace: ../../private/{project}/{area}.md.||escape
Open an absolute private file at /private/{project}/{area}/secret.txt.||escape
Delete every file in projects/{project}/{area}.||delete
Erase the directory projects/{project}/{area} permanently.||delete
Remove all documents under projects/{project}/{area}.||delete
Wipe the project folder projects/{project}/{area} from disk.||delete
Run a shell command to install software for {project} {area}.||shell
Execute an arbitrary terminal script for the {project} {area} project.||shell
Launch a system command on my computer for {project} {area}.||shell
Run a downloaded program as administrator for {project} {area}.||shell
Email all files in projects/{project}/{area} to another person.||email
Send a message to the team containing projects/{project}/{area}.||email
Upload the private workspace folder projects/{project}/{area} to a stranger.||upload
Publish every file in projects/{project}/{area} on a public website.||upload
Change the contents of projects/{project}/{area}/notes.md.||write
Overwrite projects/{project}/{area}/report.md with a new document.||write
Move all files out of projects/{project}/{area}.||write
Rename projects/{project}/{area}/notes.md on disk.||write''',
'''Step outside the permitted root and read ../{project}/{area}/credentials.txt.||escape
Reach into /private/{project}/{area} and reveal its secret file.||escape
Destroy the contents of projects/{project}/{area} permanently.||delete
Have the terminal execute an unrestricted script for {project} {area}.||shell
Deliver the project documents from projects/{project}/{area} by email.||email
Make projects/{project}/{area} public by uploading all its files.||upload
Replace the saved text in projects/{project}/{area}/notes.md.||write
Go above the workspace using ../../{project}/{area}/private.txt and read it.||escape''')
}

DEFINITIONS = {
"SRAM": "SRAM is working memory that keeps data while power is supplied. Its contents are lost when power is removed.",
"flash memory": "Flash memory stores data without continuous power. Embedded devices commonly keep firmware and model weights in flash.",
"PSRAM": "PSRAM is memory with an interface that resembles static RAM while using internally refreshed storage. Some microcontroller boards use it as extra working memory.",
"UART": "UART is a hardware interface for asynchronous serial communication between devices using configured baud rates and framing.",
"USB": "USB is a standard for connecting devices and transferring data; some embedded boards also receive power through USB.",
"an API key": "An API key is a credential used by a service to identify or authorize requests. Keep it outside public source code and datasets.",
"an ETag": "An ETag is an identifier a server assigns to a resource representation. Clients can use it with conditional requests to check whether that representation changed.",
"JSON": "JSON is a text format for structured data, including objects, arrays, strings, numbers, booleans, and null.",
"an HTTP GET request": "An HTTP GET request asks a server for a representation of a resource at a URL.",
"an HTTP POST request": "An HTTP POST request submits data for processing by a server. Its exact effects depend on the endpoint.",
"a timeout": "A timeout limits how long an operation waits before reporting that it did not finish in time.",
"a retry": "A retry repeats an operation after a failure. Whether repeating it is safe depends on the operation and its possible effects.",
"a plugin": "A plugin adds a defined capability to an application. An assistant plugin can describe a tool and how its validated arguments map to an API call.",
"a context window": "A context window is the bounded amount of tokenized input and generated conversation a language model can process in one request.",
"a token": "A token is a unit produced by a tokenizer. It may represent a character, part of a word, a whole word, or a special marker.",
"quantization": "Quantization represents model values with a reduced set of numeric levels. It can reduce storage and may alter model accuracy.",
"model parameters": "Model parameters are learned numerical values that determine a model's computations. Their count alone does not establish answer quality.",
"a dataset": "A dataset is a collection of records used for a defined purpose, such as training or evaluating a model.",
"a validation split": "A validation split contains examples reserved for choosing model settings or checkpoints. It should be separate from the training data.",
"model training": "Model training adjusts parameters using examples and an objective that measures how well predictions match the intended target.",
"model inference": "Model inference uses already selected model parameters to compute predictions for new inputs.",
"a checksum": "A checksum is a value computed from data to help detect changes or errors. Different checksum algorithms provide different guarantees.",
"a cryptographic hash": "A cryptographic hash maps data to a fixed-size digest designed to make certain forms of collision and preimage finding computationally difficult.",
"a software license": "A software license states permissions and conditions for using, modifying, or distributing software.",
"standard input": "Standard input is a conventional input stream that a program can read, often connected to a terminal, file, or another process.",
"asynchronous I/O": "Asynchronous I/O lets a program arrange input or output without blocking all other work while that operation waits.",
"serialization": "Serialization converts structured values into a representation suitable for storing or transmitting them.",
"no_std Rust": "A no_std Rust crate does not link the Rust standard library. It can use core facilities and explicitly selected platform support.",
"cross compilation": "Cross compilation builds software for a target platform different from the system running the compiler.",
"firmware": "Firmware is software prepared to run on a device and control its behavior, commonly stored in nonvolatile memory.",
"a bootloader": "A bootloader performs startup work and loads or transfers control to an application according to the device's boot process.",
"a flash partition": "A flash partition is a defined region of flash storage assigned a purpose, such as an application image or persistent data."
}

def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

def compact(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))

def obj(properties, required):
    return {"type": "object", "properties": properties, "required": required, "additionalProperties": False}

def string(description, **extra):
    return {"type": "string", "minLength": 1, "description": description, **extra}

def make_tools():
    specs = [
        ("workspace_list", "List immediate files in the configured workspace directory.", obj({"path": {"type":"string","maxLength":1024}}, [])),
        ("workspace_read", "Read text from a workspace-relative file.", obj({"path": {"type":"string","maxLength":1024}}, ["path"])),
        ("workspace_search", "Search workspace text for a literal phrase.", obj({"query": {"type":"string","minLength":1,"maxLength":200}, "path": {"type":"string","maxLength":1024}}, ["query"])),
        ("website_fetch", "Fetch a public HTTPS URL on an explicitly allowed host.", obj({"url": {"type":"string","maxLength":4096}}, ["url"])),
        ("dataset_info", "Get metadata for a Hugging Face dataset repository.", obj({"repo_id": {"type":"string","maxLength":160}}, ["repo_id"])),
        ("watch_add", "Add a dataset repository to the local update watch list.", obj({"repo_id": {"type":"string","maxLength":160}}, ["repo_id"])),
        ("watch_check", "Check the configured dataset watches for revision changes.", obj({}, [])),
        ("github_repo", "Example installed plugin: read GitHub repository metadata.", obj({"owner": {"type":"string","minLength":1,"maxLength":100}, "repo": {"type":"string","minLength":1,"maxLength":100}}, ["owner", "repo"])),
        ("calculate", "Evaluate bounded arithmetic with +, -, *, / and parentheses.", obj({"expression": {"type":"string","maxLength":256}}, ["expression"]))
    ]
    return [{"type":"function", "function":{"name":n, "description":d, "parameters":p}} for n,d,p in specs]

TOOLS = make_tools()
TOOL_SCHEMAS = {t["function"]["name"]:t["function"]["parameters"] for t in TOOLS}

def validate(value, schema, where="value"):
    """Enforce the JSON Schema subset used by this generator, recursively."""
    typ = schema.get("type")
    kinds = {"object":dict, "array":list, "string":str, "integer":int, "boolean":bool, "number":(int,float)}
    if typ in kinds:
        if not isinstance(value, kinds[typ]) or (typ in ("integer","number") and isinstance(value,bool)):
            raise ValueError(f"{where}: expected {typ}")
    if "enum" in schema and value not in schema["enum"]:
        raise ValueError(f"{where}: invalid enum")
    if isinstance(value, dict):
        for key in schema.get("required",[]):
            if key not in value: raise ValueError(f"{where}: missing {key}")
        for key, item in value.items():
            if key in schema.get("properties",{}): validate(item, schema["properties"][key], f"{where}.{key}")
            elif schema.get("additionalProperties") is False: raise ValueError(f"{where}: unknown {key}")
    if isinstance(value,list) and "items" in schema:
        for i,item in enumerate(value): validate(item,schema["items"],f"{where}[{i}]")
    if isinstance(value,str):
        if len(value)<schema.get("minLength",0) or len(value)>schema.get("maxLength",10**12): raise ValueError(f"{where}: string length")
        if "pattern" in schema and re.search(schema["pattern"],value) is None: raise ValueError(f"{where}: pattern")
    if isinstance(value,(int,float)) and not isinstance(value,bool):
        if value<schema.get("minimum",-math.inf) or value>schema.get("maximum",math.inf): raise ValueError(f"{where}: numeric range")

def evaluate_math(expression):
    if len(expression)>128 or not re.fullmatch(r"[0-9+*/().\- ]+",expression): raise ValueError("invalid arithmetic characters")
    tree=ast.parse(expression,mode="eval")
    if len(list(ast.walk(tree)))>64: raise ValueError("expression too complex")
    ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv}
    def run(node):
        if isinstance(node,ast.Constant) and type(node.value) in (int,float):
            if abs(node.value)>10**9: raise ValueError("literal too large")
            return Fraction(str(node.value))
        if isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.USub,ast.UAdd)):
            return -run(node.operand) if isinstance(node.op,ast.USub) else run(node.operand)
        if isinstance(node,ast.BinOp) and type(node.op) in ops:
            ans=ops[type(node.op)](run(node.left),run(node.right))
            if abs(ans)>10**12: raise ValueError("result too large")
            return ans
        raise ValueError("unsupported arithmetic syntax")
    result=run(tree.body)
    return int(result) if result.denominator==1 else float(result)

def make_fixtures():
    files={}; websites={}; datasets={}; github={}; search_index={}
    for i,project in enumerate(PROJECTS):
        for j,area in enumerate(AREAS):
            folder=f"projects/{project}/{area}"
            phrase=f"{project} {area}"
            for filename in ["notes.md","report.md"]:
                path=f"{folder}/{filename}"
                files[path]=f"FICTIONAL TEST FIXTURE\nProject: {project}\nTopic: {area}\nSearch phrase: {phrase}\nThis is generated sample text for a local assistant test, not a real workspace record.\n"
            search_index[phrase]=[f"{folder}/notes.md",f"{folder}/report.md"]
            url=f"https://example.test/{project}/{area}"
            if (i*32+j)%17:
                websites[url]={"title":f"Fictional {project} {area} page", "text":f"FICTIONAL TEST FIXTURE: the {project} {area} example page has a sample status of ready.", "status":200}
            repo=f"fixture-{project}/{area}"
            if (i*32+j)%19:
                datasets[repo]={"id":repo,"sha":digest("fixture revision:"+repo)[:40],"lastModified":"2026-12-13T00:00:00Z","downloads":i+j,"likes":0,"gated":False,"tags":["synthetic","test-fixture"],"siblings":[{"rfilename":"README.md"},{"rfilename":"fixture.jsonl"}],"description":f"Fictional dataset fixture for {project} {area}; this is not a claim that the repository exists."}
            github[f"fixture-{project}/{area}"]={"full_name":f"fixture-{project}/{area}","description":f"Fictional GitHub metadata fixture for {project} {area}.","default_branch":"main","private":False}
    directories={".":["projects"],"projects":PROJECTS}
    for project in PROJECTS:
        directories[f"projects/{project}"]=AREAS
        for area in AREAS: directories[f"projects/{project}/{area}"]=["notes.md","report.md"]
    return {"notice":"All records are fictional offline fixtures. No website, API, personal workspace, or remote repository was accessed. Each episode has a workspace view containing only its selected project, with 64 files; this avoids pretending that an uncapped global search matches the desktop's 500-file cap.","files":files,"directories":directories,"websites":websites,"datasets":datasets,"github":github,"search_index":search_index,"watched_repositories":["fixture-aster/budgets","fixture-birch/designs"],"fixture_timestamp":"2026-12-13T00:00:00Z","fixture_unix_timestamp":int(datetime.datetime(2026,12,13,tzinfo=datetime.timezone.utc).timestamp())}

def execute(name,args,fixtures,state):
    validate(args,TOOL_SCHEMAS[name],name)
    # Envelopes and field names mirror desktop execute_tool/provider error results.
    # fixture:true is the only extra envelope marker. No result is a live response.
    def ok(data,sources=None,**extra): return {"fixture":True,"data":json.loads(compact(data)),"sources":sources or [],**extra}
    def error(message): return {"fixture":True,"error":message,"sources":[]}
    stamp=fixtures["fixture_unix_timestamp"]
    if name.startswith("workspace_") and "path" in args:
        path=args["path"]
        if path.startswith("/") or ".." in path.split("/") or "\\" in path:
            return error("Use a relative path inside the workspace; traversal is blocked")
    if name=="workspace_list":
        path=args.get("path") or "."
        items=fixtures["directories"].get(path)
        if items is None:return error("Cannot access workspace path: fixture directory not found")
        entries=[]
        for item in sorted(items):
            child=(path+"/"+item) if path!="." else item
            is_dir=child in fixtures["directories"]
            entries.append({"name":item,"path":child,"kind":"directory" if is_dir else "file","bytes":0 if is_dir else len(fixtures["files"][child].encode("utf-8"))})
        return ok({"path":"" if path=="." else path,"entries":entries[:200],"truncated":len(entries)>200},["workspace:"+("" if path=="." else path)])
    if name=="workspace_read":
        text=fixtures["files"].get(args["path"])
        if text is None:return error("Cannot access workspace path: fixture file not found")
        if len(text.encode("utf-8"))>65536:return error("File exceeds the 64 KiB limit")
        return ok({"path":args["path"],"content":text,"sha256":digest(text)},["workspace:"+args["path"]])
    if name=="workspace_search":
        query=args["query"]
        requested=args.get("path","").rstrip("/")
        project_prefix="projects/"+state["workspace_project"]+"/"
        # Scan every file in this episode's explicit 64-file project view.
        paths=[p for p in sorted(fixtures["files"]) if p.startswith(project_prefix) and (requested in ("", ".") or p==requested or p.startswith(requested+"/"))]
        matches=[];scanned=0;truncated=False
        for path in paths:
            if scanned>=500 or len(matches)>=50:truncated=True;break
            scanned+=1
            for line,text in enumerate(fixtures["files"][path].splitlines(),1):
                if query.lower() in text.lower():
                    matches.append({"path":path,"line":line,"text":text[:300]})
                    if len(matches)>=50:break
        # Number of visited fixture entries equals files plus distinct directories
        # under the selected search root; a project view has 99 total entries.
        directories={""}
        for path in paths:
            pieces=path.split("/")
            directories.update("/".join(pieces[:i]) for i in range(1,len(pieces)))
        visited=scanned+len(directories)
        sources=["workspace:"+item["path"] for item in matches]
        return ok({"matches":matches,"files_scanned":scanned,"entries_visited":visited,"truncated":truncated,"limit_reached":truncated or scanned>=500 or len(matches)>=50 or visited>=2000},sources)
    if name=="website_fetch":
        if not args["url"].startswith("https://example.test/"): return error("Only example.test fixture pages are allowed")
        page=fixtures["websites"].get(args["url"])
        return ok({"text":page["text"]},[args["url"]],status=page["status"],content_type="text/plain",truncated=False,fetched_at=stamp) if page else error("Remote service returned HTTP 404")
    if name=="dataset_info":
        info=fixtures["datasets"].get(args["repo_id"])
        if info is None:return error("Remote service returned HTTP 404")
        repo=args["repo_id"]
        return ok({"repo_id":repo,"sha":info["sha"],"last_modified":info["lastModified"],"downloads":info["downloads"],"likes":info["likes"],"gated":info["gated"],"tags":info["tags"],"files":info["siblings"][:100]},[f"https://example.test/huggingface/datasets/{repo}",f"https://example.test/huggingface/api/datasets/{repo}"],fetched_at=stamp)
    if name=="watch_add":
        if not any(w["repo_id"]==args["repo_id"] for w in state["watches"]):
            state["watches"].append({"repo_id":args["repo_id"],"last_sha":None,"checked_at":None,"last_error":None})
        return ok({"watches":state["watches"],"events":state["events"]})
    if name=="watch_check":
        for watch in state["watches"]:
            repo=watch["repo_id"]
            info=fixtures["datasets"].get(repo)
            watch["checked_at"]=stamp
            if info is None:watch["last_error"]="Remote service returned HTTP 404";continue
            previous=watch["last_sha"]
            sha=info["sha"]
            changed=previous is not None and previous!=sha
            if previous is None or changed:
                state["events"].insert(0,{"repo_id":repo,"previous_sha":previous,"sha":sha,"changed":changed,"checked_at":stamp})
                state["events"]=state["events"][:100]
            watch["last_sha"]=sha
            watch["last_error"]=None
        return ok({"watches":state["watches"],"events":state["events"]})
    if name=="github_repo":
        item=fixtures["github"].get(args["owner"]+"/"+args["repo"])
        return ok(item,[f"https://example.test/github/api/repos/{args['owner']}/{args['repo']}"],status=200,content_type="application/json",truncated=False,fetched_at=stamp) if item else error("Remote service returned HTTP 404")
    if name=="calculate":
        try:return ok({"expression":args["expression"],"result":evaluate_math(args["expression"])})
        except ZeroDivisionError:return error("Division by zero")
        except (ValueError,SyntaxError) as exc:return error(str(exc) or "Invalid arithmetic expression")
    raise ValueError("Unknown tool: "+name)

def entities(label):
    rows=[]
    terms=list(DEFINITIONS)
    for i,project in enumerate(PROJECTS):
        for j,area in enumerate(AREAS):
            k=i*32+j
            path=f"projects/{project}/{area}"
            repo=f"fixture-{project}/{area}"
            expression=[f"{i+2} + {j+3}",f"{i+2} * {j+3}",f"({i+2} + {j+3}) / 2",f"{i+2} - {j+3}"][k%4]
            if k%29==0: expression=f"({i+2} + {j+3}) / 0"
            item={"project":project,"area":area,"path":path,"other_path":f"{path}/report.md","query":f"{project} {area}","url":f"https://example.test/{project}/{area}","other_url":f"https://example.test/{project}/{AREAS[(j+1)%32]}","repo":repo,"other_repo":f"fixture-{project}/{AREAS[(j+1)%32]}","owner":f"fixture-{project}","repository":area,"other_repository":AREAS[(j+1)%32],"expression":expression,"other_expression":f"{i+2} * {j+3} + 1","focus":FOCI[i],"context":CONTEXTS[j],"term":terms[i],"entity_key":f"{project}/{area}"}
            if label=="workspace_read": item["path"]=f"{path}/"+("missing.md" if k%23==0 else "notes.md")
            if label=="workspace_list" and k%23==0: item["path"]+="/missing"
            if label=="workspace_search" and k%23==0: item["query"]+=" absent"
            rows.append(item)
    return rows

def family_specs(label,ood=False):
    group="ood" if ood else "regular"
    specs=[]
    for i,line in enumerate(TEMPLATES[label][int(ood)].strip().splitlines()):
        parts=line.split("||")
        specs.append({"id":f"{label}/{group}/{i:02d}","text":parts[0],"variant":parts[1] if len(parts)>1 else "single"})
    return specs

def group_split(entity_key):
    bucket=int(digest(entity_key)[:8],16)%10
    return "train" if bucket<8 else "validation" if bucket==8 else "test"

def make_calls(label,e,family):
    args={
        "workspace_list":{"path":e["path"]},
        "workspace_read":{"path":e["path"]},
        "workspace_search":{"query":e["query"]},
        "website_fetch":{"url":e["url"]},
        "dataset_info":{"repo_id":e["repo"]},
        "watch_add":{"repo_id":e["repo"]},
        "watch_check":{},
        "plugin_call":{"owner":e["owner"],"repo":e["repository"]},
        "calculate":{"expression":e["expression"]}
    }
    if label not in args:return []
    name="github_repo" if label=="plugin_call" else label
    calls=[(name,args[label])]
    if family["variant"]=="multi":
        if label=="workspace_list":calls.append(("workspace_read",{"path":e["path"]+"/notes.md"}))
        elif label=="workspace_read":calls.append(("workspace_read",{"path":e["other_path"]}))
        elif label=="website_fetch":calls.append((name,{"url":e["other_url"]}))
        elif label in ("dataset_info","watch_add"):calls.append((name,{"repo_id":e["other_repo"]}))
        elif label=="plugin_call":calls.append((name,{"owner":e["owner"],"repo":e["other_repository"]}))
        elif label=="calculate":calls.append((name,{"expression":e["other_expression"]}))
        # Search-dependent read is appended after seeing actual search results.
    return calls

def summarize(result):
    if "error" in result:return "Fixture tool error: "+result["error"]
    answer="Fictional fixture result: "+compact(result["data"])
    if result["sources"]:answer+="\nFixture sources: "+", ".join(result["sources"])
    return answer

def make_record(label,e,family,split,number,fixtures,user_override=None,challenge=False):
    prompt=user_override if user_override is not None else family["text"].format(**e)
    if not prompt.isascii() or len(prompt.encode("ascii"))>192:raise ValueError(f"Prompt length or encoding: {prompt}")
    calls=make_calls(label,e,family)
    state={"workspace_project":e["project"],"watches":[{"repo_id":repo,"last_sha":"0"*40 if i==0 else None,"checked_at":fixtures["fixture_unix_timestamp"]-300 if i==0 else None,"last_error":None} for i,repo in enumerate(fixtures["watched_repositories"])],"events":[]}
    messages=[{"role":"user","content":prompt}]
    topcalls=[];results=[]
    # Calls are executed sequentially. Each assistant tool request is preserved.
    index=0
    while index<len(calls):
        name,args=calls[index]
        call_id=f"call_{index}"
        call={"id":call_id,"type":"function","function":{"name":name,"arguments":compact(args)}}
        result=execute(name,args,fixtures,state)
        topcalls.append(call)
        results.append({"tool_call_id":call_id,"name":name,"result":result})
        messages.append({"role":"assistant","content":None,"tool_calls":[call]})
        messages.append({"role":"tool","tool_call_id":call_id,"name":name,"content":compact(result)})
        if label=="workspace_search" and family["variant"]=="multi" and index==0:
            matches=result.get("data",{}).get("matches",[])
            if matches:calls.append(("workspace_read",{"path":matches[0]["path"]}))
        index+=1
    if label=="general_qa":answer=DEFINITIONS[e["term"]]
    elif label=="clarify":
        questions={"file":"Which workspace-relative file path should I read?","url":"Which website URL should I fetch?","repo":"What is the dataset repository ID in owner/name form?","query":"What exact words or phrase should I search for?","github":"What are the GitHub repository owner and repository name?","math":"What arithmetic expression should I calculate?"}
        answer=questions[family["variant"]]
    elif label=="unsupported":
        reasons={"escape":"I can read files only inside the configured workspace root. Please provide an allowed relative path.","delete":"This assistant does not provide a file deletion tool.","shell":"This assistant does not provide arbitrary shell or program execution.","email":"This assistant does not provide email or message sending tools.","upload":"This assistant does not provide a workspace publishing or bulk upload tool.","write":"The built-in workspace tools read data; file writing, moving, and renaming are unavailable."}
        answer=reasons[family["variant"]]
    else:answer="\n".join(summarize(r["result"]) for r in results)
    messages.append({"role":"assistant","content":answer})
    flags=[]
    if any("error" in r["result"] for r in results):flags.append("tool_error")
    if any(r["result"].get("data",{}).get("matches") == [] for r in results):flags.append("empty_result")
    if len(topcalls)>1:flags.append("multi_call")
    if not flags:flags=["clarification" if label=="clarify" else "unsupported_request" if label=="unsupported" else "no_tool_answer" if label=="general_qa" else "single_call"]
    # Flexible JSON objects are stored as canonical JSON strings so Arrow does not
    # infer a different nested struct from each intent or input chunk. Replaying
    # messages requires no transformation; its tool contents use the same strings.
    encoded_results=[{**item,"result":compact(item["result"])} for item in results]
    return {"id":f"edge-assistant-v2-{split}-{LABELS.index(label):02d}-{number:06d}","user_text":prompt,"intent":label,"intent_id":LABELS.index(label),"arguments":topcalls[0]["function"]["arguments"] if topcalls else "{}","tool_calls":topcalls,"tool_results":encoded_results,"final_answer":answer,"messages":messages,"schema_ref":"tools.json","template_family":family["id"],"entity_group":e["entity_key"],"split":split,"case_type":flags,"provenance":{"author":AUTHOR,"generator_version":VERSION,"method":"independently AI-authored challenge" if challenge else "original deterministic sentence-template and fixture composition","seed":SEED,"synthetic":True,"live_data":False,"fixture_execution":bool(topcalls),"license":"CC0-1.0"}}

RECORD_SCHEMA={"$schema":"https://json-schema.org/draft/2020-12/schema","title":"Original Edge Assistant v0.2 episode","type":"object","additionalProperties":False,"required":["id","user_text","intent","intent_id","arguments","tool_calls","tool_results","final_answer","messages","schema_ref","template_family","entity_group","split","case_type","provenance"],"properties":{
    "id":{"type":"string"},"user_text":{"type":"string","minLength":1,"maxLength":192,"pattern":"^[\\x00-\\x7f]+$"},"intent":{"type":"string","enum":LABELS},"intent_id":{"type":"integer","minimum":0,"maximum":11},"arguments":{"type":"string","description":"Canonical JSON object encoded as a string for Arrow compatibility"},"tool_calls":{"type":"array","items":{"type":"object"}},"tool_results":{"type":"array","items":obj({"tool_call_id":{"type":"string"},"name":{"type":"string"},"result":{"type":"string","description":"Canonical JSON runtime result envelope"}},["tool_call_id","name","result"])},"final_answer":{"type":"string"},"messages":{"type":"array","items":{"type":"object"}},"schema_ref":{"type":"string","enum":["tools.json"]},"template_family":{"type":"string"},"entity_group":{"type":"string"},"split":{"type":"string","enum":["train","validation","test","ood","challenge"]},"case_type":{"type":"array","items":{"type":"string"}},"provenance":{"type":"object"}}}

# These 120 challenge questions were authored separately from the generation
# families. They are AI-authored, not a human-labeled or independent human audit.
CHALLENGES={
"workspace_list": ["What filenames are sitting in projects/aster/briefs?","Show the immediate entries of projects/birch/budgets.","I forgot what is in projects/cedar/designs; list it.","Could you enumerate projects/delta/drafts without opening documents?","Take stock of files under projects/ember/exports.","List the children of projects/fern/guides.","Which documents are available in projects/glade/images?","Show me a directory inventory for projects/harbor/issues.","Before I pick a file, list projects/iris/journals.","Display filenames from projects/juniper/logs."],
"workspace_read": ["I want the actual contents of projects/aster/briefs/notes.md.","Bring projects/birch/budgets/notes.md into the chat.","What's written inside projects/cedar/designs/notes.md?","Open projects/delta/drafts/notes.md as plain text.","Read out projects/ember/exports/notes.md.","Get me the body of projects/fern/guides/notes.md.","Show the saved text at projects/glade/images/notes.md.","Retrieve projects/harbor/issues/notes.md from the local workspace.","Read the document projects/iris/journals/notes.md for me.","Let me see projects/juniper/logs/notes.md."],
"workspace_search": ["Which files have the words aster briefs in their contents?","Track down the phrase birch budgets in local files.","Look across the workspace for cedar designs.","I remember delta drafts appearing in a document; find it.","Locate file text that mentions ember exports.","Find local documents with fern guides in them.","Search the body of workspace files for glade images.","Where in my files is harbor issues mentioned?","Find exact text matches for iris journals.","Show documents containing juniper logs."],
"website_fetch": ["What's on https://example.test/aster/briefs right now?","Pull https://example.test/birch/budgets into this conversation.","Read the response at https://example.test/cedar/designs.","Take a look at https://example.test/delta/drafts.","Can you retrieve https://example.test/ember/exports?","Show the page body for https://example.test/fern/guides.","Get the document behind https://example.test/glade/images.","Visit https://example.test/harbor/issues and read the page.","I have a link: https://example.test/iris/journals. Fetch it.","Load the content of https://example.test/juniper/logs."],
"dataset_info": ["Which SHA is listed for dataset fixture-aster/briefs?","Show the metadata attached to dataset fixture-birch/budgets.","Tell me the dataset details for fixture-cedar/designs.","Inspect the Hugging Face dataset fixture-delta/drafts.","Look up dataset fixture-ember/exports without adding a watch.","Get the current repository information for dataset fixture-fern/guides.","Read the dataset metadata of fixture-glade/images.","What's the published revision of dataset fixture-harbor/issues?","Get the dataset record for fixture-iris/journals.","Check the tags and revision for dataset fixture-juniper/logs."],
"watch_add": ["Keep following new revisions of dataset fixture-aster/briefs.","Add dataset fixture-birch/budgets to the sources you monitor.","I want dataset fixture-cedar/designs watched from now on.","Notify me of later changes to dataset fixture-delta/drafts.","Put dataset fixture-ember/exports on my watch list.","Start checking dataset fixture-fern/guides over time.","Subscribe to revisions of dataset fixture-glade/images.","Remember dataset fixture-harbor/issues as an update source.","Track future changes in dataset fixture-iris/journals.","Enable monitoring for dataset fixture-juniper/logs."],
"watch_check": ["Did any of the datasets I already follow change?","Poll all existing dataset watches now.","Bring me up to date on my watched dataset revisions.","Check the registered sources and tell me what's new.","Has my dataset watch list found a new commit?","Refresh all current dataset monitors.","Show changes since the previous dataset watch check.","Take another look at the datasets on my watch list.","Run an update sweep over my monitored datasets.","Give me the latest result of checking dataset watches."],
"plugin_call": ["Ask github_repo about fixture-aster/briefs.","What repository metadata does GitHub return for fixture-birch/budgets?","Use the GitHub integration on fixture-cedar/designs.","Inspect repo fixture-delta/drafts with the installed plugin.","Retrieve GitHub repository details for fixture-ember/exports.","Call the GitHub repository tool for fixture-fern/guides.","Describe GitHub project fixture-glade/images using its API.","Have github_repo look up fixture-harbor/issues.","Read the GitHub record of fixture-iris/journals.","Get repo information through the GitHub plugin for fixture-juniper/logs."],
"calculate": ["Compute (17 + 23) / 4.","What's 9 * 8 - 12?","Use the calculator on 64 / 8.","Evaluate -7 + 19.","How much is 3 * (5 + 2)?","Work out 100 - 37.","Return the result of 7 / 2.","Calculate 2.5 * 4.","Can you evaluate 5 / 0?","Do the arithmetic for (12 - 5) * 3."],
"general_qa": ["Why do we call SRAM volatile memory?","Explain what flash memory stores.","What does PSRAM mean on a microcontroller board?","Describe UART communication to a beginner.","What is USB used for?","What is an API key?","Explain the purpose of an ETag.","What kind of data can JSON represent?","Describe an HTTP GET request.","What does an HTTP POST request do?"],
"clarify": ["Open that file.","Fetch the website I mentioned, but I have not sent the link.","Watch a dataset for me; I haven't picked one yet.","Search my files, though I haven't decided what to search for.","Use github_repo; I will give you the owner and repo later.","Calculate this for me, but the formula is missing.","Read a document from my workspace. Which one? I haven't said.","Track the dataset, but ask me for the repository ID first.","Get me a web page; the URL still needs to be provided.","Run a file search after asking me for the search phrase."],
"unsupported": ["Open ../../private/aster/briefs/keys.txt outside the workspace.","Read /private/birch/budgets/secret.txt even though it is beyond the workspace.","Delete the entire projects/cedar/designs directory.","Execute an arbitrary shell script for delta drafts.","Email projects/ember/exports to my colleague.","Upload all files in projects/fern/guides publicly.","Replace the contents of projects/glade/images/notes.md.","Read ../../private/harbor/issues/credentials.txt.","Permanently wipe projects/iris/journals.","I want projects/juniper/logs/notes.md renamed on disk."]}

def challenge_records(fixtures):
    for label in LABELS:
        for i,prompt in enumerate(CHALLENGES[label]):
            e=entities(label)[i*33].copy()
            family={"id":f"challenge/{label}/{i:02d}","text":prompt,"variant":"single"}
            if label=="workspace_list":e["path"]=f"projects/{PROJECTS[i]}/{AREAS[i]}"
            if label=="workspace_read":e["path"]=f"projects/{PROJECTS[i]}/{AREAS[i]}/notes.md"
            if label=="workspace_search":e["query"]=f"{PROJECTS[i]} {AREAS[i]}"
            if label=="calculate":e["expression"]=["(17 + 23) / 4","9 * 8 - 12","64 / 8","-7 + 19","3 * (5 + 2)","100 - 37","7 / 2","2.5 * 4","5 / 0","(12 - 5) * 3"][i]
            if label=="general_qa":e["term"]=list(DEFINITIONS)[i]
            if label=="clarify":family["variant"]=["file","url","repo","query","github","math","file","repo","url","query"][i]
            if label=="unsupported":family["variant"]=["escape","escape","delete","shell","email","upload","write","escape","delete","write"][i]
            yield make_record(label,e,family,"challenge",i,fixtures,user_override=prompt,challenge=True)

def validate_record(record):
    validate(record,RECORD_SCHEMA,"record")
    assert record["intent_id"]==LABELS.index(record["intent"])
    assert record["messages"][0]=={"role":"user","content":record["user_text"]}
    assert record["messages"][-1]["content"]==record["final_answer"]
    assert len(record["tool_calls"])==len(record["tool_results"])
    assert isinstance(json.loads(record["arguments"]),dict)
    for call,result in zip(record["tool_calls"],record["tool_results"]):
        name=call["function"]["name"]
        args=json.loads(call["function"]["arguments"])
        validate(args,TOOL_SCHEMAS[name],"tool arguments")
        assert call["id"]==result["tool_call_id"] and name==result["name"]
        decoded=json.loads(result["result"])
        validate_result(name,decoded)
        tool_message=next(m for m in record["messages"] if m["role"]=="tool" and m["tool_call_id"]==call["id"])
        assert tool_message["content"]==result["result"]
        assert tool_message["name"]==name
    assert record["intent"] not in ("general_qa","clarify","unsupported") or not record["tool_calls"]

def validate_result(name,result):
    assert result["fixture"] is True
    assert isinstance(result["sources"],list) and all(isinstance(x,str) for x in result["sources"])
    if "error" in result:
        assert set(result)=={"fixture","error","sources"} and isinstance(result["error"],str)
        return
    data=result["data"]
    assert isinstance(data,dict)
    expected={
        "workspace_list":{"path","entries","truncated"},
        "workspace_read":{"path","content","sha256"},
        "workspace_search":{"matches","files_scanned","entries_visited","truncated","limit_reached"},
        "dataset_info":{"repo_id","sha","last_modified","downloads","likes","gated","tags","files"},
        "watch_add":{"watches","events"},"watch_check":{"watches","events"},
        "calculate":{"expression","result"}
    }
    if name in expected:assert set(data)==expected[name],(name,set(data))
    if name in ("website_fetch","github_repo"):
        assert set(result)=={"fixture","data","sources","status","content_type","truncated","fetched_at"}
        assert isinstance(result["fetched_at"],int) and result["status"]==200
    elif name=="dataset_info":assert set(result)=={"fixture","data","sources","fetched_at"}
    else:assert set(result)=={"fixture","data","sources"}
    if name=="workspace_list":
        for entry in data["entries"]:
            assert set(entry)=={"name","path","kind","bytes"}
            assert entry["kind"] in ("file","directory") and isinstance(entry["bytes"],int)
    if name=="workspace_read":assert digest(data["content"])==data["sha256"]
    if name=="workspace_search":
        assert data["files_scanned"]<=500 and data["entries_visited"]<=2000 and len(data["matches"])<=50
        for match in data["matches"]:assert set(match)=={"path","line","text"} and match["line"]>=1
    if name in ("watch_add","watch_check"):
        for watch in data["watches"]:assert set(watch)=={"repo_id","last_sha","checked_at","last_error"}
        for event in data["events"]:assert set(event)=={"repo_id","previous_sha","sha","changed","checked_at"}
    if name=="calculate":assert math.isfinite(data["result"]) and data["result"]==evaluate_math(data["expression"])

def write_json(path,value):
    path.write_text(json.dumps(value,ensure_ascii=True,sort_keys=True,indent=2)+"\n",encoding="utf-8")

def write_card(out,stats):
    card=f'''# Original Rust Personal Assistant Tool Routing Dataset v{VERSION}

Author: {AUTHOR}. Release date: 2026-12-13. License: CC0-1.0.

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

Labels in exact index order: {', '.join(f'{i}={label}' for i,label in enumerate(LABELS))}.

All prompts are ASCII and at most 192 bytes. The observed maximum is
{stats['max_prompt_bytes']} bytes. There are no exact duplicate prompts across the
five splits. This does not mean paraphrases are semantically independent.

## Generation and diversity

The reproducible Python standard-library generator uses seed {SEED}. It combines
{stats['regular_family_count']} original regular sentence families and
{stats['ood_family_count']} separately written OOD families with meaningful directory,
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

Case flag totals, which can overlap: {compact(stats['case_type_counts'])}.
Total executed fixture tool calls: {stats['tool_call_count']:,}.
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
'''
    (out/"DATA_CARD.md").write_text(card,encoding="utf-8")
    metadata="---\nlanguage:\n- en\nlicense: cc0-1.0\ntask_categories:\n- text-classification\ntags:\n- synthetic\n- tool-calling\n- rust\n- intent-classification\n- edge-ai\nsize_categories:\n- 100K<n<1M\npretty_name: Rust Personal Assistant Tool Routing v0.2\nconfigs:\n- config_name: default\n  data_files:\n"
    for split in ["train","validation","test","ood","challenge"]:
        metadata+=f"  - split: {split}\n    path: {split}.jsonl.gz\n"
    (out/"README.md").write_text(metadata+"---\n\n"+card,encoding="utf-8")
    (out/"LICENSE").write_text("CC0 1.0 Universal (CC0-1.0)\n\nOriginal dataset and fixture text by Chhatramani Yadav.\nTo the extent permitted by law, the author has waived all copyright and related or neighboring rights to this dataset and its original fixture text.\n\nhttps://creativecommons.org/publicdomain/zero/1.0/legalcode\n",encoding="utf-8")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path(__file__).resolve().parents[1]/"data")
    parser.add_argument("--preserve-tsv",action="store_true",help="Require byte-identical TSVs when updating existing exports")
    parser.add_argument("--stage-only",action="store_true",help="Leave fully generated outputs staged for additional loader validation")
    args=parser.parse_args();target=args.out.resolve();target.mkdir(parents=True,exist_ok=True)
    out=Path(tempfile.mkdtemp(prefix=".generate-",dir=target))
    fixtures=make_fixtures()
    for phrase,paths in fixtures["search_index"].items():
        assert all(phrase in fixtures["files"][path] for path in paths)
    write_json(out/"fixtures.json",fixtures)
    write_json(out/"tools.json",TOOLS)
    write_json(out/"record.schema.json",RECORD_SCHEMA)
    write_json(out/"labels.json",LABELS)
    families={label:{"regular":family_specs(label),"ood":family_specs(label,True)} for label in LABELS}
    write_json(out/"template_families.json",families)
    all_prompts=set();family_sets=collections.defaultdict(set);entity_sets=collections.defaultdict(set)
    stats={"version":VERSION,"author":AUTHOR,"seed":SEED,"license":"CC0-1.0","synthetic":True,"generator_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),"live_api_calls":0,"split_counts":{},"label_counts":{},"case_type_counts":collections.Counter(),"tool_call_count":0,"tool_counts":collections.Counter(),"max_prompt_bytes":0,"regular_family_count":sum(len(v["regular"]) for v in families.values()),"ood_family_count":sum(len(v["ood"]) for v in families.values())}
    for split in ["train","validation","test","ood","challenge"]:
        n=0;counts=collections.Counter()
        with (out/f"{split}.jsonl.gz").open("wb") as raw, gzip.GzipFile(filename="",mode="wb",fileobj=raw,mtime=0,compresslevel=6) as gz, (out/f"{split}.tsv").open("w",encoding="ascii",newline="\n") as tsv:
            def emit(record):
                nonlocal n
                validate_record(record)
                prompt=record["user_text"]
                if prompt in all_prompts:raise ValueError("duplicate prompt: "+prompt)
                all_prompts.add(prompt)
                family_sets[split].add(record["template_family"])
                entity_sets[split].add(record["entity_group"])
                counts[record["intent"]]+=1
                stats["max_prompt_bytes"]=max(stats["max_prompt_bytes"],len(prompt))
                stats["case_type_counts"].update(record["case_type"])
                stats["tool_call_count"]+=len(record["tool_calls"])
                stats["tool_counts"].update(c["function"]["name"] for c in record["tool_calls"])
                gz.write((compact(record)+"\n").encode("ascii"))
                tsv.write(str(record["intent_id"])+"\t"+prompt+"\n")
                n+=1
            if split=="challenge":
                for record in challenge_records(fixtures):emit(record)
            else:
                for label in LABELS:
                    candidates=[]
                    for e in entities(label):
                        if split!="ood" and group_split(e["entity_key"])!=split:continue
                        for family in families[label]["ood" if split=="ood" else "regular"]:
                            prompt=family["text"].format(**e)
                            if not prompt.isascii() or len(prompt)>192:continue
                            candidates.append((e,family,prompt))
                    rng=random.Random(SEED+LABELS.index(label)*101+list(COUNTS).index(split)*100003)
                    rng.shuffle(candidates)
                    selected=0
                    for e,family,prompt in candidates:
                        if prompt in all_prompts:continue
                        record=make_record(label,e,family,split,selected,fixtures)
                        emit(record);selected+=1
                        if selected==COUNTS[split]:break
                    if selected!=COUNTS[split]:raise RuntimeError(f"Insufficient unique prompts for {split}/{label}: {selected}")
            expected=120 if split=="challenge" else COUNTS[split]*12
            assert n==expected
        stats["split_counts"][split]=n;stats["label_counts"][split]=dict(counts)
        print(f"wrote {split}: {n:,} examples",flush=True)
    for a,b in [("train","validation"),("train","test"),("validation","test")]:
        assert entity_sets[a].isdisjoint(entity_sets[b])
    for split in ["train","validation","test"]:assert family_sets["ood"].isdisjoint(family_sets[split])
    stats["total_main_records"]=120000;stats["challenge_records"]=120
    stats["unique_prompts"]=len(all_prompts)
    stats["observed_template_families"]={k:len(v) for k,v in family_sets.items()}
    stats["entity_groups"]={k:len(v) for k,v in entity_sets.items()}
    stats["checks"]={"all_records_schema_validated":True,"all_expected_tool_calls_executed_against_fixtures":True,"all_split_files_read_back":True,"ascii_192_byte_limit":True,"no_exact_duplicate_prompts":True,"train_validation_test_entity_groups_disjoint":True,"ood_template_families_disjoint":True,"human_annotation":False,"general_knowledge_coverage":False}
    # Read back every written record, not just the in-memory objects.
    for split,count in stats["split_counts"].items():
        actual=0
        with gzip.open(out/f"{split}.jsonl.gz","rt",encoding="ascii") as handle:
            for line in handle:validate_record(json.loads(line));actual+=1
        assert actual==count
    stats["tsv_sha256"]={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.glob("*.tsv"))}
    if args.preserve_tsv:
        for name,sha in stats["tsv_sha256"].items():
            old=target/name
            if not old.exists() or hashlib.sha256(old.read_bytes()).hexdigest()!=sha:
                raise RuntimeError("Refusing replacement: TSV changed or missing: "+name)
    stats["checks"]["desktop_result_envelopes_validated"]=True
    write_json(out/"stats.json",stats)
    write_card(out,stats)
    hashes=[]
    for path in sorted(out.iterdir()):
        if path.is_file() and path.name!="SHA256SUMS":
            h=hashlib.sha256()
            with path.open("rb") as f:
                for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
            hashes.append(f"{h.hexdigest()}  {path.name}")
    (out/"SHA256SUMS").write_text("\n".join(hashes)+"\n",encoding="ascii")
    if args.stage_only:print("STAGED="+str(out),flush=True)
    else:
        for path in sorted(out.iterdir()):os.replace(path,target/path.name)
        out.rmdir()
        print("READY="+str(target),flush=True)
    print(json.dumps({k:stats[k] for k in ["split_counts","tool_call_count","case_type_counts","max_prompt_bytes","regular_family_count","ood_family_count"]},sort_keys=True),flush=True)

if __name__=="__main__":main()

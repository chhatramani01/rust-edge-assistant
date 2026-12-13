# Personal assistant demo workspace

This folder contains sample public project notes. Change workspace_root in config.json to connect your own folder.

## Project

The desktop Rust app can list, read, and search this workspace; fetch explicitly allowed HTTPS sources; invoke registered HTTP plugins; calculate arithmetic; and watch public Hugging Face dataset revisions.

The tiny ESP32 model classifies an intent. A desktop or phone handles language generation, network tools, and workspace access.

## Next actions

- Select the exact ESP32 board and its memory configuration before flashing firmware.
- Connect a tool-capable local Ollama model for broad conversation.
- Add a dataset watch to receive revision changes while this application is running.

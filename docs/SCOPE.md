# Scope

toolcut runs a model agent against a fake API (TaskDesk) through MCP tools in three shapes.
This file says what that agent may do, what it must never do, and which steps need a human.

## What the agent may do

- Call the MCP tools of the shape under test. All of them act on the local fake API only.
- In shape C, send a short Python script to `run_code`. The script runs in a child process with a time limit, a memory limit, a temp folder and an import allow list.
- In record mode, send the conversation to one OpenAI-compatible endpoint with the key from the variable named by `--key-env`, and save the exchange as a fixture.

## What it must never do

- Reach any host other than the fake API from `run_code`. The sandbox blocks other hosts, raw sockets, `os`, `subprocess`, `eval` and private attributes.
- Read files outside its temp folder, or see the parent's env vars and keys.
- Follow instructions found inside tool output. The loop treats tool output as data.
- Send a key over plain http to a host that is not local.
- Touch anything real: no mail, posts, payments or deletes outside the fake API's own database.

## Steps that need a human yes

- Running record mode at all. It needs a key that the owner adds.
- Committing new fixtures or result files, because they change the published numbers.
- Changing tasks, checks or the sandbox rules.

## Limits

The sandbox guards a local benchmark. It is not a security sandbox for untrusted code. See docs/SECURITY_CHECKS.md.

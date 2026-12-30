---
name: lab-readme
description: Create or update the README.md of a lab day in labs/day-NN-*/. Use when the user says a lab day is finished, done or complete, or asks to document a lab or explain how to use it.
---

# Lab README

Write `labs/day-NN-<topic>/README.md` so that someone who has never seen the lab can understand what it is for, how it is built and how to run it.

## Pick the lab

Use the day the user names. If none is named, take the highest-numbered folder under `labs/`, and say which one you chose.

## Read before writing

- Every source file, test, script and notebook in the lab folder, plus the list of files in `data/`.
- `pyproject.toml`, `.env.example` and the root `README.md`.
- `git log` and `git diff` for the lab, to see what this day added.
- The previous day's README, to explain what changed since then.

## Check the commands

Run each command from the repo root before putting it in the README. If one fails, give a form that works, or state that it fails and why. Do not run anything that calls a paid API or overwrites committed results without asking; mark those commands as not verified.

## Sections

Use this order and leave out any that does not apply.

1. **Title and goal**: what the lab tries to solve and why it matters, in two to four sentences.
2. **What you will learn**: the few main ideas.
3. **Architecture**: a Mermaid flowchart of the data flow, then a short table of the files and what each one does.
4. **Setup**: Python packages, system tools (with install commands) and environment variables.
5. **How to use it**: numbered steps from a fresh clone to a first result, each command followed by what you should see.
6. **Try it yourself**: two or three experiments, naming what to change and what to compare.
7. **Tests**: how to run all tests and a single one.
8. **Results**: measured numbers, only if a run or a committed file shows them.
9. **Limitations and next step**: what the lab does not handle.

## Writing rules

- Write for a developer who is new to RAG. Use short sentences and explain each term the first time.
- Link to files with relative links. Folder names containing spaces need `%20`.
- Describe what the code does now, not what was planned. Report a bug you notice to the user instead of fixing it here.
- Never copy values from `.env`.
- If a README already exists, update it and keep the author's own notes and conclusions.

## Finish

Add or update the lab's row in the Labs table of the root `README.md`, linking to the lab README. Then tell the user what you verified and what you did not.

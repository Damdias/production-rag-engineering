---
name: root-readme
description: Update the root README.md so it lists and links every finished lab that has its own README. Use after a lab README is created or changed, or when the user asks to update the main or root-level README.
---

# Root README

The root `README.md` is the front page of the repo. It says what the project is, how to set it up, what each lab does, and where the full instructions are. The root holds a short summary of each lab; full details belong in the lab's own README.

## Find the labs

List `labs/day-*/` and check which have a `README.md`.

- With a README: read it, then list the lab and link it.
- Without a README: do not link a missing file. Tell the user, and offer to create it with the `lab-readme` skill.
- If the root README holds details for one lab, move them into that lab's README before removing them. Keep the author's notes and conclusions, and fix relative links.

## Keep these sections

1. Title and one or two sentences on the project.
2. **Labs** table: day, linked lab name, what you build, what you need beyond `uv sync`. Order by day.
3. **Lab summaries**: one `## Day NN: <name>` section per linked lab, at most about 12 lines: the goal, the main points, one command to try it with the expected result, and a link to the lab README. Rewrite a summary whenever its lab README changes.
4. **Getting started**: prerequisites, `uv sync`, and the `.env` variables named in `.env.example`, with no values from `.env`.
5. **Running tests**: one working command for each lab that has tests.

Add nothing about labs or folders that have no content yet. Keep any other section the author wrote.

## Check before finishing

- Every relative link points to a file that exists.
- Every command runs from the repo root, or is marked as not verified. Do not run commands that call a paid API or overwrite committed results without asking.
- Each table row and lab summary matches what the lab's README says, and every linked lab has both.

Then tell the user which labs you linked, which have no README, and anything you moved.

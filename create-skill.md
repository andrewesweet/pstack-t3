---
name: create-skill
description: Write and verify a portable skill for the active T3 Code provider.
---
# Create a skill

Choose a unique lowercase name with hyphens, at most 64 characters. Check the active catalog for conflicts. Use the project's skill directory when the workflow belongs to the repo. Ask before replacing a personal skill.

Create NAME/SKILL.md. Start with a YAML block between two lines of three hyphens. Set name to NAME and description to one quoted sentence describing the task and when to use it. Follow with the steps, inputs, expected result, and a way to verify it. Keep long examples in references/ and executable helpers in scripts/. Link files relative to SKILL.md. Include the dependencies and how to get them.

Parse the YAML, check local links, run the helpers on a fixture, and check that a fresh provider session lists the skill. Try a matching request and a near miss.

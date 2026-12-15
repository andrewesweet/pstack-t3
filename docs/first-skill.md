# Run your first skill

Use a sample release request to see how pstack restates a goal. This exercise
uses Codex in T3 Code. It requires an [existing installation](installation.md)
and a signed-in provider.

1. Open a new T3 conversation with Codex. Type `$pstack-in-your-own-words`.
   The skill picker should show the matching entry.
2. Select the skill and send this request.

   > We release by hand every morning. Schedule a daily release and publish
   > only when the tests pass. Restate the goal without changing any files.

3. Check the reply. It should mention both the daily schedule and the requirement
   to pass tests before publishing. The agent should leave your files alone.
4. In a new conversation, select `$pstack-poteto-help` and ask which skill helps
   with test-driven development. Look for `$pstack-tdd` in the reply.

You have run a skill and found another by its purpose. If the picker has no
matching entry, [check the provider catalogue](installation.md#check-the-provider-catalogue).

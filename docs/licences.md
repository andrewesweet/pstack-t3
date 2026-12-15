# Licence and credits

The [MIT licence](../LICENSE) covers the adapter and its create-skill workflow.
The generated workflows adapt pstack and three Cursor Team Kit skills for T3 Code.
Original authors retain their copyrights. The full notices are below.

| Component | Credit | Licence |
| --- | --- | --- |
| [pstack](https://github.com/cursor/plugins/tree/main/pstack) skills, agents, playbooks and scripts | Lauren Tan | [MIT](../LICENSES/pstack.txt) |
| [Cursor Team Kit](https://github.com/cursor/plugins/tree/main/cursor-team-kit) control-cli, control-ui and deslop | Eric Zakariasson, copyright Cursor | [MIT](../LICENSES/cursor-team-kit.txt) |
| [Commander](https://github.com/tj/commander.js) for the PR watcher | TJ Holowaychuk | [MIT](../LICENSES/commander.txt) |
| [Pele](https://github.com/obsidianmd/pele) for statecharts | kepano | [MIT](../LICENSES/pele.txt) |
| [Lucide](https://lucide.dev) rotate-ccw icon in Pele | Lucide Icons and Contributors | [ISC, included in Pele's notice](../LICENSES/pele.txt) |

[upstream.json](../upstream.json) pins both plugins to one commit. The production
Bun locks pin the two packages. Each installed skill carries a `LICENSE.pstack-t3`
file with its applicable notices.
The provider trees also retain both plugin licences. The packages retain their
own notices. T3 Code, the providers and external tools such as Java, TLC and
Lean are installed separately under their respective licences.

Updates stop for review if a plugin or production package changes its licence
text or declaration, or if a new production package appears.
[Review an upstream change](maintenance.md#review-an-upstream-licence-change).

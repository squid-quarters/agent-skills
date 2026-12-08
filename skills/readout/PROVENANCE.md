# Readout origin and attribution

Dois Koh created Readout. Squid Quarters first distributed this portable
edition in [agent-skills](https://github.com/squid-quarters/agent-skills).
The first public edition retains the entry point, authoring guides, HTML
template, render checker, checker tests, and original MIT notice from
Dois Koh’s reviewed portable Readout export, revision 3. This edition
replaces the export’s draft README and provenance and bundles the
Squid Quarters MIT terms as [LICENSE](LICENSE).

The inherited diagram conventions draw on Cathryn Lavery’s Diagram Design.
The original Readout recorded no upstream revision. The template and its
sample are Readout’s own, and the skill bundles no Diagram Design assets.
[Diagram Design](https://github.com/cathrynlavery/diagram-design)

Keep the inherited MIT terms and copyright in [NOTICE](NOTICE) with copies
of the skill. The same original notice is also embedded in the
[template](assets/template.html). Retain that comment in standalone reports
made from the template.

## Export fingerprints

The revision 3 export manifest has SHA-256
`a2f6f282476894fd036b636147ccb7791c9d1bb0e37c2910c586201b43023234`.
The retained files below match it byte for byte. From the repository root,
save the block to a file and run `shasum -a 256 -c <file>` or
`sha256sum -c <file>`. The checker is executable (Git mode `100755`).

```text
7c08c339162709924fea03ca67cafe7b2d4d0fcade520fa7aeb73c153f55d9b9  skills/readout/NOTICE
330483150c2d0639eb0bbc547377b59bf0961486ce1a0cb62fed7784496d86de  skills/readout/SKILL.md
767f41dd60ecfb57474eb18aaf91aff7488f547bb4b2a602d3ce729f4ed242f5  skills/readout/assets/template.html
d832aa5d59a4af19a267d2d915ee4833318e2ff9c75663c988cb20b65c5e23bd  skills/readout/references/choices.md
12b4ee5a158c8941f24edde6f2f386d3a4e7a0bbceb39c6c03f57572e82fe5b8  skills/readout/references/layout.md
2f6c2c3b53985393e4770277b17c6688ca254c7ec07e6c1c6f2ca5578a49f955  skills/readout/references/writing.md
9c772d037b6ba0d93101694f38b053ac6da426480130e72ec860bfeb92ce19ec  skills/readout/scripts/check-render.py
9763c8673000b129209950d7fb8c41c882bb448b9a108df4562d83d3b2f4297d  tests/test_check_render.py
```

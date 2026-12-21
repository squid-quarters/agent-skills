# Readout origin and attribution

Dois Koh created Readout. Squid Quarters first distributed this portable
edition in [agent-skills](https://github.com/squid-quarters/agent-skills).
Its source is Dois Koh’s reviewed portable Readout export, revision 3.
The public edition adapts the entry point, decision and layout guides,
HTML template, checker and tests for standalone decisions and local browser
delivery. It also replaces the export’s draft README and provenance and
bundles the Squid Quarters MIT terms as [LICENSE](LICENSE).

The [interactive comparison guide](references/interactive-comparisons.md)
adapts Dois Koh’s later Readout guidance to this edition’s offline reports.
Readers share custom settings separately from the report’s lettered answers.

The inherited diagram conventions draw on Cathryn Lavery’s Diagram Design.
The original Readout recorded no upstream revision. The template and its
sample are Readout’s own, and the skill bundles no Diagram Design assets.
[Diagram Design](https://github.com/cathrynlavery/diagram-design)

Keep the inherited MIT terms and copyright in [NOTICE](NOTICE) with copies
of the skill. The same original notice is also embedded in the
[template](assets/template.html). Retain that comment in standalone reports
made from the template.

## Export fingerprints

The revision 3 baseline export manifest has SHA-256
`a2f6f282476894fd036b636147ccb7791c9d1bb0e37c2910c586201b43023234`.
That manifest identifies the earlier export. The files below still match
it byte for byte. From the repository root,
save the block to a file and run `shasum -a 256 -c <file>` or
`sha256sum -c <file>`. The checker is executable (Git mode `100755`).

```text
7c08c339162709924fea03ca67cafe7b2d4d0fcade520fa7aeb73c153f55d9b9  skills/readout/NOTICE
2f6c2c3b53985393e4770277b17c6688ca254c7ec07e6c1c6f2ca5578a49f955  skills/readout/references/writing.md
```

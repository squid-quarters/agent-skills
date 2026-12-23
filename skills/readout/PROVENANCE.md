# Readout origin and attribution

Dois Koh created Readout. Squid Quarters first distributed this portable
edition in [agent-skills](https://github.com/squid-quarters/agent-skills).
Its source is Dois Koh’s reviewed portable Readout export, revision 3.
The public edition adapts the entry point, decision and layout guides,
HTML template, checker and tests for standalone decisions and local browser
delivery. It also replaces the export’s draft README and provenance.

The slide shape, visual design, writing guide and
[interactive comparison guide](references/interactive-comparisons.md)
adapt Dois Koh’s later Readout design to this edition’s offline reports.
Readers share custom settings separately from the report’s lettered answers.

The inherited diagram conventions draw on Cathryn Lavery’s Diagram Design.
The original Readout recorded no upstream revision. The template and its
sample are Readout’s own, and the skill bundles no Diagram Design assets.
[Diagram Design](https://github.com/cathrynlavery/diagram-design)

One [LICENSE](LICENSE) holds the MIT terms, with a copyright line for Dois
Koh and one for Squid Quarters. Keep it with copies of the skill. The same
text is also embedded in the [template](assets/template.html). Retain that
comment in standalone reports made from the template.

## Export fingerprints

The revision 3 baseline export manifest has SHA-256
`a2f6f282476894fd036b636147ccb7791c9d1bb0e37c2910c586201b43023234`.
That manifest identifies the earlier export. No file in this edition still
matches it byte for byte. The files below did in Readout 0.1.0, at commit
`59a8ab9a1b8bdafc321f4862e804ebb134fd64fa`. To verify them, check out that
commit, save the block to a file and run `shasum -a 256 -c <file>` or
`sha256sum -c <file>` from the repository root.

```text
7c08c339162709924fea03ca67cafe7b2d4d0fcade520fa7aeb73c153f55d9b9  skills/readout/NOTICE
2f6c2c3b53985393e4770277b17c6688ca254c7ec07e6c1c6f2ca5578a49f955  skills/readout/references/writing.md
```

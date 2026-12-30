# Skill releases

Use the full commit SHA with the [installation and recovery guide](README.md#install-either-skill-in-a-codex-project).
For a ZIP install, select the named skill archive under Assets. The automatic source archives contain the whole repository.

## [Readout 0.2.2](https://github.com/squid-quarters/agent-skills/releases/tag/readout-v0.2.2)

Uses the verified commit [`fc4e38fe6d3ce344c3ee76062a29467ab0eedf4a`](https://github.com/squid-quarters/agent-skills/commit/fc4e38fe6d3ce344c3ee76062a29467ab0eedf4a).
Spoken stays at 0.1.0.

Before opening a report, the checker now rejects script tags that load code and links that run JavaScript. Put the report's own code in the file. Escape quoted markup, including examples in titles and text areas. See the [source check and its limits](https://github.com/squid-quarters/agent-skills/blob/fc4e38fe6d3ce344c3ee76062a29467ab0eedf4a/skills/readout/references/layout.md) and [#17](https://github.com/squid-quarters/agent-skills/issues/17).

- [`skills/readout`](https://github.com/squid-quarters/agent-skills/tree/fc4e38fe6d3ce344c3ee76062a29467ab0eedf4a/skills/readout) · [`readout-v0.2.2.zip`](https://github.com/squid-quarters/agent-skills/releases/download/readout-v0.2.2/readout-v0.2.2.zip)
- ZIP SHA-256 `4c79ad4dbcceabffa8d6229d70f6342d72abfc907ae78359233747226983b907`

## [Readout 0.2.1](https://github.com/squid-quarters/agent-skills/releases/tag/readout-v0.2.1)

Uses the verified commit [`70c34c2e8df6a39b74ea7d09439a34451e9f8572`](https://github.com/squid-quarters/agent-skills/commit/70c34c2e8df6a39b74ea7d09439a34451e9f8572).
Spoken stays at 0.1.0.

The checker refuses a report that could open another web address by itself, for example through someone else's text pasted in as raw HTML ([#13](https://github.com/squid-quarters/agent-skills/issues/13)). It can't notice every way, so put someone else's text in as text. A report whose own buttons use `onclick` attributes now fails: use `addEventListener` in its script. So can a function or variable of its own called `open` or `location`: rename it. Readout now draws its diagrams with [Diagram Design](https://github.com/cathrynlavery/diagram-design), a separate skill to install as well.

- [`skills/readout`](https://github.com/squid-quarters/agent-skills/tree/70c34c2e8df6a39b74ea7d09439a34451e9f8572/skills/readout) · [`readout-v0.2.1.zip`](https://github.com/squid-quarters/agent-skills/releases/download/readout-v0.2.1/readout-v0.2.1.zip)
- ZIP SHA-256 `fe929e539d9776fd7caa7878147a1716bc71047d67aa44e96b634bd45e7a5d82`

## [Readout 0.2.0](https://github.com/squid-quarters/agent-skills/releases/tag/readout-v0.2.0)

Uses the verified commit [`2a687767b8c65320ec505c75637b8a1fc99f0b27`](https://github.com/squid-quarters/agent-skills/commit/2a687767b8c65320ec505c75637b8a1fc99f0b27).
Spoken stays at 0.1.0.

Create offline reports with one headline and at most one short paragraph on each slide, pictures first, and live controls where a reader would want to change something. The checker runs on agent-browser 0.26.0 and 0.45.1. A report made with 0.1.0 needs the 0.1.0 checker, which needs agent-browser 0.26.0.

- [`skills/readout`](https://github.com/squid-quarters/agent-skills/tree/2a687767b8c65320ec505c75637b8a1fc99f0b27/skills/readout) · [`readout-v0.2.0.zip`](https://github.com/squid-quarters/agent-skills/releases/download/readout-v0.2.0/readout-v0.2.0.zip)
- ZIP SHA-256 `5df2ecba5cd7e1ac5eb1c08f18e78633bc261f3c1d1bdc25e83ede972f2ddaf5`

## Spoken and Readout 0.1.0

Both releases use the verified commit [`59a8ab9a1b8bdafc321f4862e804ebb134fd64fa`](https://github.com/squid-quarters/agent-skills/commit/59a8ab9a1b8bdafc321f4862e804ebb134fd64fa).

### [Spoken 0.1.0](https://github.com/squid-quarters/agent-skills/releases/tag/spoken-v0.1.0)

Create a chaptered audiobook and offline reader with local narration, a listening edit and synchronized playback.

- [`skills/spoken`](https://github.com/squid-quarters/agent-skills/tree/59a8ab9a1b8bdafc321f4862e804ebb134fd64fa/skills/spoken) · [`spoken-v0.1.0.zip`](https://github.com/squid-quarters/agent-skills/releases/download/spoken-v0.1.0/spoken-v0.1.0.zip)
- ZIP SHA-256 `294904dbb5aed50839722cd305bba2d67937b20dacecb69415e871533469655d`

### [Readout 0.1.0](https://github.com/squid-quarters/agent-skills/releases/tag/readout-v0.1.0)

Create offline reports with report-local replies. The new comparison guide shows how readers can vary assumptions and share custom settings.

- [`skills/readout`](https://github.com/squid-quarters/agent-skills/tree/59a8ab9a1b8bdafc321f4862e804ebb134fd64fa/skills/readout) · [`readout-v0.1.0.zip`](https://github.com/squid-quarters/agent-skills/releases/download/readout-v0.1.0/readout-v0.1.0.zip)
- ZIP SHA-256 `5cfcb11d2f415b2333cf3a9b932c8b20954f24ac2feb6e5e6f925c948d85b898`

## Earlier Readout snapshot

[Readout at 8248e33](https://github.com/squid-quarters/agent-skills/tree/8248e332852f604ef5013abf13ca52b9b3eec515/skills/readout)
introduced offline reports, report-local decisions and a combined reply.
Its verified pin is `8248e332852f604ef5013abf13ca52b9b3eec515`.

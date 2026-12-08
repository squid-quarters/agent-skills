# Readout releases

## First publication pending

Readout ships an offline HTML template, an authoring guide and a render
checker. The reader selects across report-local decisions and copies one
combined reply for the originating chat. Individual answers can also be copied.

The release note will name the full published Git commit SHA and the skill
path `skills/readout`. Use that immutable SHA in the
[installation commands](README.md) once it is available.
[GitHub releases](https://github.com/squid-quarters/agent-skills/releases)

After publication, verify the actual commit from the public URL in a clean
consumer project. Check discovery, the offline smoke and rollback before
recording the verified pin in the release note.

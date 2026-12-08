# Readout releases

## First publication pending

Readout ships an offline HTML template, an authoring guide and a render
checker. The template includes per-option copy controls for report-local
decisions. The reader returns the copied answer to the originating chat.

The release note will name the full published Git commit SHA and the skill
path `skills/readout`. Use that immutable SHA in the
[installation commands](README.md) once it is available.
[GitHub releases](https://github.com/squid-quarters/agent-skills/releases)

After publication, verify the actual commit from the public URL in a clean
consumer project. Check discovery, the offline smoke and rollback before
recording the verified pin in the release note.

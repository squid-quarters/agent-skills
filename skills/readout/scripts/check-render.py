#!/usr/bin/env python3
"""Render a readout at 1280 and 375 px, in light and dark, and fail on what a reader would hit.

Fails on: sideways scrolling, content or chart labels cut off at the edge, a headline over
three lines at 1280 px, sample slides left in from the template, external assets, broken
internal links, an accent too light for white text, arrow keys or the light/dark
switch not working.

Before opening the report, the checker rejects script elements with a source address, javascript:
addresses, inline event attributes (onload, onclick), meta refresh, and scripts that call
window.open or set the page's location. It also checks HTML in a frame's srcdoc. It reads the
script's text, so it can miss an address opened another way. See references/layout.md.

A slide fails when it does not have exactly one title, when it has a subtitle or more than one
paragraph, or when the steps of a traced flow are not numbered from 1. What is marked data-exact
(text to approve in a <blockquote>, samples inside a <figure>) is left out of these rules and of the
word limits, and a note says how many words that was.

A diagram (svg class "dg") fails when its text renders under 11 px at either width, runs outside
the drawing, overlaps other text or spills out of its box, when a connector is slanted, when it
has more than nine boxes, or when it lacks role="img", a <title> or a <desc>.

Wording patterns are advisory unless --strict-copy is set. They flag summary and label headlines, a
headline that leads with a count ("Five rules ..."), counts work items, is built on a contrast
("X, not Y") or reads as a slogan (under five words, two sentences, a colon or dash before a
punchline, Title Case), a question outside a decision slide, a slide that counts work items
three times or more, counts about the readout itself, stock filler and teaser phrases, a run of
clipped sentences of three words or fewer, a headline or line that starts with a code (R-1, ABC-123) before
saying what it is, a sentence over 35 words, a card over 60, a table column of short quoted
fragments and text that points at the layout ("the second row is", "as above"). They also hold
the paragraph to 45 words, or 32 beside a figure, and the whole slide to 80 words, table cells
and option costs included. The title, link names in the sources and status tags do not count.

Decision sections use report-local IDs in order (D1, D2, ...), matching fragments, and
one native copy control per option. Each of two or more options has a tradeoff, and one
is recommended. The checker exercises keyboard selection, copying an answer or a reply,
and denied-clipboard fallback.
Placeholder IDs are structural findings even when wording checks are disabled. It notes,
without failing, slides taller than the desktop window, a report with no diagram or chart,
a flow left in words and a table worth splitting.

It saves a screenshot of every slide in every combination (a tall slide gets one per
window-height: 04a, 04b) and a capture of the copy fallback during the interactive probe.
Passing is not the review: look at the screenshots.

Needs the `agent-browser` CLI; tested with 0.26.0 and 0.45.1. It runs its own browser session and
closes it. A browser it launches cannot reach the network. Stdlib only.

Exit code: 0 clean, 1 findings, 2 the check could not run.
"""
import argparse
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import tempfile

SIZES = ((1280, 800, 1), (375, 812, 2))  # width, height, device pixel ratio
SCHEMES = ('light', 'dark')
MIN_ACCENT_CONTRAST = 5.5  # white on the accent; leaves 4.5:1 for accent-coloured text on the tinted paper
MAX_HEADLINE_LINES = 3
SAMPLE_TITLE = 'Readout Template'
SHOT_NAME = re.compile(r'^(1280|375)-(light|dark)-(\d\d[a-z]?|answers)\.png$')
OFFLINE_POLICY = {
    'default-src': {"'none'"}, 'style-src': {"'unsafe-inline'"},
    'script-src': {"'unsafe-inline'"}, 'img-src': {'data:', 'blob:'},
    'base-uri': {"'none'"}, 'form-action': {"'none'"},
}
# Nothing a report asks for may leave the machine. Chromium gets a proxy that refuses every connection,
# loopback included, and may not send WebRTC around it. `network route` cannot do this: its patterns mean
# different things in different agent-browser versions, and it never sees WebSockets, WebRTC or new tabs.
NO_NETWORK = ('--proxy-server=http://127.0.0.1:9', '--proxy-bypass-list=<-loopback>',
              '--webrtc-ip-handling-policy=disable_non_proxied_udp')
# Chromium ranks some of these above --proxy-server wherever they stand, and reads nothing after a bare --.
OVERRIDES_NO_NETWORK = re.compile(r'--?(no-proxy-server|proxy-[a-z-]+)(=.*)?|--', re.I)
CSP_PRAGMA = 'content-security-policy'
HTML_SPACE = ' \t\n\r\f'
# The offline policy stops requests. It does not stop a script from opening a window or moving the page, and
# either can carry the report's text to the address it opens. The search and hash of the current address are left
# alone: a hash is a place in the report. A var called location is the window's own, so it moves the page; a let
# or const is not.
_WINDOW = r'(?<![\w$])(?:window|self|top|parent|opener|globalThis|document|frames)\s*(?:\?\.|\.)\s*'
_LOCATION = rf'(?:{_WINDOW}|(?<![\w$.]))location'
LEAVES_PAGE = re.compile(
    rf'{_WINDOW}open\s*(?:\?\.\s*)?\(|(?<![\w$.])(?<!function )open(?:\s*\?\.\s*)?\('
    rf'|(?<!let )(?<!const )(?<!-){_LOCATION}(?:\s*\.\s*href)?\s*=(?![=>])'
    rf'|{_LOCATION}\s*(?:\?\.|\.)\s*(?:assign|replace)\s*(?:\?\.\s*)?\('
    r'|(?<![\w$])navigation\s*(?:\?\.|\.)\s*navigate\s*(?:\?\.\s*)?\(')
# With a space, "open (" is also plain English, so it counts only outside comments and strings, and not after a word.
SPACED_OPEN = re.compile(r'(?:(?<![\w$.])(?<![\w$.][ \t])|(?<=\breturn )|(?<=\bawait )|(?<=\belse )|(?<=\bvoid ))open\s+\(')
COMMENT_OR_STRING = re.compile(r"""//[^\n]*|/\*.*?\*/|'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*"|`(?:\\.|[^`\\])*`""", re.S)
# The browser moves such a template into a part of the page that a script can't look into.
SHADOW_TEMPLATE = re.compile(r'<template\b[^<]*?shadowrootmode', re.I)
EVENT_ATTRIBUTE = re.compile(r'on[a-z]+', re.I)
DATA_TYPE = re.compile(r'\s*(?:[\w.+/-]*json|importmap)\s*(?:;.*)?', re.I)  # a script element that never runs
SCRIPT_ADDRESS = ('href', 'xlink:href', 'src', 'action', 'formaction', 'data')
JAVASCRIPT_URL = re.compile(r'[\x00-\x20]*javascript:', re.I | re.ASCII)


class ReportHead(HTMLParser):
    """Read the retained notice and the CSP before opening a generated file."""

    def __init__(self, notice):
        super().__init__()
        self.notice = notice
        self.has_notice = False
        self.policy_count = 0
        self.valid_policy = False
        self.in_head = False
        self.past_policy_position = False
        self.scripts = []
        self.in_script = False
        self.exits = []

    def look_for_exits(self, tag, attrs):
        """Note what could leave the page without a script, and the frames and scripts that could with one."""
        self.in_script = tag == 'script' and not DATA_TYPE.fullmatch(next((value or '' for name, value in attrs if name == 'type'), ''))
        if self.in_script:
            self.scripts.append('')
        for name, value in attrs:
            if EVENT_ATTRIBUTE.fullmatch(name):
                self.exits.append(event_attribute_finding(tag, name))
            elif name == 'srcdoc' and value:
                inner = ReportHead(self.notice)
                inner.feed(value)
                inner.close()
                self.exits += inner.exit_findings()
            elif tag == 'script' and name in ('src', 'href', 'xlink:href'):
                self.exits.append(f'<script> has a {name} attribute. Keep report code inline or remove the tag. {ESCAPE}')
            elif name in SCRIPT_ADDRESS and JAVASCRIPT_URL.match(re.sub(r'[\t\n\r]', '', value or '')):
                self.exits.append(f'<{tag}> has a javascript: address in {name}, which runs as a script. {ESCAPE}')
        if tag == 'meta' and any(name == 'http-equiv' and (value or '').strip(HTML_SPACE).lower() == 'refresh'
                                 for name, value in attrs):
            self.exits.append(REFRESH)

    def handle_data(self, data):
        if self.in_script:
            self.scripts[-1] += data

    def exit_findings(self):
        return list(dict.fromkeys(self.exits + script_findings(self.scripts)))

    def handle_starttag(self, tag, attrs):
        self.look_for_exits(tag, attrs)
        self.in_head = self.in_head or tag == 'head'
        if self.in_head and tag not in {'head', 'meta', 'title'}:
            self.past_policy_position = True
        if tag != 'meta' or not any(name == 'http-equiv' and (value or '').strip(HTML_SPACE).lower() == CSP_PRAGMA
                                    for name, value in attrs):
            return
        self.policy_count += 1
        attributes = dict(attrs)
        # HTML discards subsequent occurrences of an attribute. Reject ambiguity
        # before using the dictionary, which would keep the last value instead.
        if (not self.in_head or self.past_policy_position or len(attributes) != len(attrs)
                or attributes['http-equiv'].lower() != CSP_PRAGMA):
            return
        policy = {}
        for directive in (attributes.get('content') or '').split(';'):
            directive = directive.strip(HTML_SPACE)
            if not directive:
                continue
            name, *sources = re.split(r'[ \t\n\r\f]+', directive)
            name = name.lower()
            if name in policy:
                return
            policy[name] = set(sources)
        self.valid_policy = policy == OFFLINE_POLICY

    def handle_endtag(self, tag):
        if tag == 'head':
            self.in_head = False
        if tag == 'script':
            self.in_script = False

    def handle_comment(self, data):
        self.has_notice |= self.notice in data


REFRESH = 'a meta refresh moves the reader to another page by itself. Remove it.'
ESCAPE = 'Put quoted or pasted text in as text, with <, > and & escaped.'


def event_attribute_finding(tag, name):
    return (f'<{tag}> has the inline event attribute {name}, which runs as a script. {ESCAPE} '
            "For the report's own control, use addEventListener in its script.")


def code_only(script):
    """The script without its comments and strings. What a template string works out in ${...} is code, so it stays."""
    return COMMENT_OR_STRING.sub(lambda match: f" {' '.join(re.findall(r'[$]{(.*?)}', match[0], re.S))} "
                                 if match[0][0] == '`' else ' ' if match[0][0] == '/' else '""', script)


def script_findings(scripts):
    """What a script says that opens a window or moves the page."""
    said = {}
    for script in scripts:
        code = code_only(script)
        for match in (*LEAVES_PAGE.finditer(script), *LEAVES_PAGE.finditer(code), *SPACED_OPEN.finditer(code)):
            said[''.join(match.group(0).split())] = None
    return [f'a script opens or moves to another address ("{what}"). Remove it: a reader leaves a report only by '
            f"following a link. If this is the report's own function or variable, rename it. {ESCAPE}" for what in said]


def standalone_findings(path):
    notice = Path(__file__).resolve().parents[1].joinpath('LICENSE').read_text(encoding='utf-8').strip()
    report = ReportHead(notice)
    source = Path(path).read_text(encoding='utf-8-sig')
    report.feed(source)
    report.close()
    findings = report.exit_findings()
    if SHADOW_TEMPLATE.search(source):
        findings.append(f'a template has shadowrootmode, which hides its content from this check. Remove the attribute. {ESCAPE}')
    if not report.has_notice:
        findings.append('the standalone HTML is missing the complete bundled MIT notice comment.')
    if report.policy_count != 1 or not report.valid_policy:
        findings.append('the offline Content Security Policy is missing, changed, ambiguous or too late. '
                        'Keep one template policy meta tag near the start of <head>, with unique attributes and directives.')
    return findings

# Headlines that only name a section. Compared after lowercasing and dropping punctuation.
LABEL_HEADLINES = {
    'summary', 'executive summary', 'overview', 'agenda', 'introduction', 'intro', 'background',
    'context', 'conclusion', 'conclusions', 'next steps', 'recommendation', 'recommendations',
    'findings', 'key findings', 'results', 'options', 'the options', 'risks', 'the problem',
    'the solution', 'goal', 'goals', 'the goal', 'objectives', 'thank you', 'thanks', 'questions',
    'q and a', 'qa', 'tldr', 'at a glance', 'in one minute', 'takeaways', 'key takeaways',
    'what we did', 'what was done', 'what i did', 'what was built', 'what we built', 'what changed',
}
# Framing that is banned as a headline, though the same words can be honest in a sentence.
HEADLINE_PATTERNS = (
    (r'\bin (one|a|1|two|2|three|3|five|5) minutes?\b', 'a summary headline'),
    (r'\bat a glance\b', 'a summary headline'),
    (r'^(\d+|two|three|four|five|six|seven|eight|nine|ten|several|some|a few) (\w+ )?(things|ways|reasons|points|items|'
     r'lessons|observations|notes)\b', "a count of the slide's own rows"),
    (r'\btake-?aways?\b', 'a summary headline'),
    (r'^((a|an|the|quick|brief|short|executive) )*(summary|recap|overview)( of\b|:|$)|\b(summary|recap|overview)$',
     'a summary headline'),
)
# A code from the source, a tracker or the deck: one letter and a number (R-1, S7, D41), or two to five
# letters, a hyphen and a number (ABC-123, CVE-2024-3094). Letters run into a number with no hyphen (EC2, FY25,
# ES2022) are more often names than ids, so they pass. Quotes, brackets and bullets before it are skipped.
CODE = re.compile(r'^[\s"“‘\'(\[•·–—-]*((?:[A-Z]-?|[A-Z]{2,5}-)\??\d+[a-z]?)(?!\w)')
# Tokens of that shape that are everyday words: quarters and halves of a year, percentiles and priorities (P95, P1),
# weeks, character sets, hashes and ciphers, standards, model families, and a few products named that way.
# M1 is left out on purpose: as often a milestone as a chip.
EVERYDAY_CODES = re.compile(r'^(Q[1-4]|H[12]|P\d+|W\d{1,2}|UTF-\d+|SHA-\d+|AES-\d+|ISO-\d+|COVID-19|GPT-\d+[a-z]?|'
                            r'S3|V8|K8s|[AH]100)$')
MAX_SENTENCE_WORDS = 35  # most should be under 25; the room is for one that joins a cause to its effect
MAX_CARD_WORDS = 60
MIN_HEADLINE_WORDS = 5
MAX_TALLIES = 2  # counts of work items on one slide
MIN_DIAGRAM_TEXT = 11  # px, as rendered
MAX_DIAGRAM_BOXES = 9
MAX_FLOW_STEPS = 8  # connectors a reader follows in one trace
# The length of a slide, title apart. Past these it makes two points, or describes in words what a figure would show.
# Beside a figure the paragraph is shorter, because the drawing already shows how it works.
MAX_PARAGRAPH_WORDS = 45
MAX_WORDS_BESIDE_FIGURE = 32
MAX_SLIDE_WORDS = 80
MAX_TABLE_SIDE = 4  # columns or rows, before a table is worth splitting

# A count: a number word, or digits. "One" is left out: a single thing is not a tally.
NUMBER_WORDS = (r'(?:(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)(?:-(?:one|two|three|four|five|six|seven|'
                r'eight|nine))?|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|'
                r'sixteen|seventeen|eighteen|nineteen|a dozen|dozens of|hundreds of|several|a few|'
                r'a handful of|a couple of|a number of|multiple|numerous)')
# What makes a number a measure and not a count: a unit, a month or a year.
UNITS = (r'(?:%|percent|ms|milliseconds?|s|secs?|seconds?|mins?|minutes?|h|hrs?|hours?|days?|weeks?|months?|'
         r'quarters?|years?|x|times|kb|mb|gb|tb|bytes?|px|pt|k|m|bn|thousand|million|billion|cents?|dollars?|'
         r'pounds?|euros?|km|kg|per cent)')
MONTHS = (r'(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|'
          r'oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)')
# A headline that leads with a count: "Five rules now lag ...", "The three options ...", "All 46 tests pass".
# A currency sign before the number is not skipped, so "$90 a month ..." is not a count.
COUNT_LED = re.compile(r'^[\s"“‘\'(\[]*(?:(?:all|the|these|those|only|just|about|around|nearly|almost|over|under|'
                       r'at least|more than|fewer than|up to|another|a further)\s+)*'
                       rf'(\d[\d,.]*|{NUMBER_WORDS})(?![\w%:/-])\s*(.*)$', re.I | re.S)
# A share of a whole is a measure: "3 of 4 builds", "two in five", "two thirds of the time".
PROPORTION = re.compile(rf'^(?:(?:out )?(?:of|in) (?:the |every )?(?:\d|{NUMBER_WORDS}\b)|(?:hal(?:f|ves)|thirds?|fifths?|tenths?)\b)',
                        re.I)
# HTTP status codes name a kind of response: "500 errors spike ..." is not five hundred of anything.
STATUS = re.compile(r'(?:400|401|403|404|408|409|410|422|429|500|502|503|504) (?:errors?|responses?|pages?|status|codes?)\b',
                    re.I)
# A number that belongs to the name before it ("Postgres 16 fixes ...", "step 2 checks ...").
LABEL = re.compile(r'(?:\b(?:step|phase|stage|part|line|version|release|v|PR|issue|day|week)|#)\s*$', re.I)
# Tally nouns that are as often verbs: "Node 20 runs the tests", "Python 3 changes the default".
VERB_LIKE = r'(?:fixes|changes|checks|tests|runs|reviews|issues|commits|comments|tasks)'
# The things a report tallies when it relays work instead of explaining it.
TALLY_NOUNS = (r'(?:findings|issues|problems|defects|bugs|errors|warnings|rules|files|checks|tests|PRs|'
               r'pull requests|commits|runs|rounds|reviews|reviewers|agents|subagents|workers|changes|fixes|tasks|tickets|'
               r'comments|gaps|categories|themes|areas)')
TALLY = re.compile(rf'(?<![\w$£€.#/-])(?:\d[\d,]*|{NUMBER_WORDS}) (?:of (?:the|these|those|them|its|our) )?'
                   rf'(?:(?!{UNITS}\b)[\w-]+ ){{0,2}}?{TALLY_NOUNS}\b', re.I)
# A headline built on a contrast: what it is set against what it is not.
CONTRAST_HEADLINE = (
    r',\s+not\b(?! yet\b)',
    r'\s[–—-]\s*not\b',
    r'\bnot (just|only|merely|simply)\b',
    r'\bnot\b[^,.;:]{1,30},? but\b',
    r"\b(is|are|was|were)(n['’]t| not)\b[^.?!]*[,;:–—]\s*(it|they|that|this)(['’]s|['’]re| is| are| was)\b(?! (why|because)\b)",
    r'^(less|fewer|more)\b[^,]*,\s*(more|less|fewer)\b',
)
# A flow written out in words. Arrows typed into the text, or a chain of "then".
ARROW = re.compile(r'->|→|=>|⇒|➜|➔')
THEN = re.compile(r'\b((?<!and )then|after that|afterwards|finally|lastly)\b', re.I)
# A short quoted fragment: a quote of up to 12 words, with at most a few words after it ("(changelog)").
QUOTED = re.compile(r'^["“‘«\'](?P<quote>[^"”’»]+)["”’»\'][.,;:!?]*\s*(?P<rest>.*)$', re.S)
MAX_FRAGMENT_WORDS, MAX_ATTRIBUTION_WORDS = 12, 4
# Quoted cells are honest when the words are the subject (an error message, a plan's name, a flag's value), so a
# column counts only when its heading says it holds evidence: "In its words", "Quote", "Verbatim", or just "Source"
# or "Notes" (not "Data source", "Release notes", "Proposed wording" or "What it says").
EVIDENCE_HEADING = re.compile(r'\b(quotes?|quoted|in \w+(\W\w+)? words|verbatim|excerpts?|evidence)\b|'
                              r'^\W*(sources?|notes?)\W*$', re.I)
# Text that points at the layout ("the second row is", "the card on the left shows", "as above") instead of saying
# the thing. A position word counts only before a presenting verb, and only for a part the slide has: rows and
# columns on a slide with a table, cards and panels on one with cards. So "the first build", "the right fix",
# "below 2 seconds" and "lower left is better" pass, and so does "the left panel scrolls" on a design review.
_SIDE = r'(first|second|third|fourth|fifth|sixth|last|top|bottom|middle|upper|lower|left|right|left-hand|right-hand)'
_POINTS = r'(is|are|shows?|lists?|says?|gives?|marks?|means?|compares?|covers?|holds?|has)\b'
# The rows component counts as cards.
_TABLE_PARTS, _CARD_PARTS = r'(rows?|columns?|cols?|cells?)', r'(cards?|panels?|boxe?s|box|tiles?|rows?)'
LAYOUT_PARTS = (
    ('table', rf'\bthe {_SIDE} {_TABLE_PARTS} {_POINTS}'),
    ('cards', rf'\bthe {_SIDE} {_CARD_PARTS} {_POINTS}'),
    ('cards', rf'\b{_CARD_PARTS} (on|to) the (left|right) {_POINTS}'),
)
LAYOUT_PATTERNS = (
    r'\b(as|shown|listed|see) (above|below)\b(?!\s*[\d$£€~<>≈-])',
    r'\bthe (?!ones?\b|level|layer|floor|line|limit|threshold)[\w-]+ (above|below)(?=[\s,;.)]|$)(?!\s+(the|a|an|its|our|their|it|this|that)\b)(?!\s*[\d$£€~<>≈-])',
    r'\b(the|this|that) (table|chart|figure|diagram|cards|panels) (above|below)\b(?!\s+(the|a|an|its|our|their)\b)',
    r'\b(the|see) (previous|next|last|earlier|following) slide\b',
    r'\b(see|read|check|look at|go back to|back to|turn to|scroll to) (the|this|that) ([\w-]+ ){0,2}slide\b(?![\s-]+(deck|show|rule|notes)\b)',
    r'\b(as|shown|listed|set out|explained) on (the|this|that) ([\w-]+ ){0,2}slide\b(?![\s-]+(deck|show|rule|notes)\b)',
)


# Banned anywhere on a slide.
# A count of things the reader has to answer. A year, a version or a step number is not a count.
TODO_COUNT = (r'(?<![#.\w-])(?<!version )(?<!step )(?<!phase )(?<!pr )(?!(?:19|20)\d\d\b)'
              r'(\d+|two|three|four|five|six|seven|eight|nine|ten|several|a few) ')
TODO_ASK = r'(approval|decision|answer|sign-off|go-ahead|review|call|say-so|input|confirmation|ok|okay|reply|response|feedback|merge)\b'
# Words between the count and its verb. A unit, a month or a time of day there means the number measures or dates something.
TODO_GAP = r'(?:of (?:its|the|these|those|them) )?(?:(?!(?:attempts?|tries|am|pm|' + MONTHS + '|' + UNITS + r')\b)[\w-]+ )'
TEXT_PATTERNS = (
    (r'\btl;?dr\b', 'summary filler'),
    (r'\bkey take-?aways?\b', 'summary filler'),
    (r'\bin a nutshell\b', 'summary filler'),
    (r'\bthe bottom line\b', 'summary filler'),
    (r'\bto (sum up|summari[sz]e)\b', 'summary filler'),
    (r"\blet['’]s (dive|dig|take a look|unpack|explore)\b", 'throat-clearing'),
    (r'\b(deep )?dive in(to)?\b', 'throat-clearing'),
    (r"\bhere['’]s (the thing|what|why|how)\b", 'throat-clearing'),
    (r"\bit['’]?s worth noting\b|\bit is worth noting\b", 'throat-clearing'),
    (r'\bwithout further ado\b', 'throat-clearing'),
    (r'\bat the end of the day\b', 'throat-clearing'),
    (r"\bin today['’]s (world|landscape|fast-paced|digital|age|era)\b", 'throat-clearing'),
    (r'\bgame[- ]chang\w*', 'a hype word'),
    (r'\bseamless(ly)?\b', 'a hype word'),
    (r'\bcutting[- ]edge\b', 'a hype word'),
    (r'\brevolutionary\b', 'a hype word'),
    (r'\b(world|best)[- ]in[- ]class\b|\bworld[- ]class\b', 'a hype word'),
    (r'\bsupercharg\w*', 'a hype word'),
    (r'\bnext[- ]level\b', 'a hype word'),
    (r'\bblazing(ly)?\b', 'a hype word'),
    (r'\bdelv(e|es|ed|ing)\b', 'a stock word'),
    (r'\btapestry\b', 'a stock word'),
    (r'\btestament to\b', 'a stock word'),
    (r'\bholistic(ally)?\b', 'a stock word'),
    (r'\bsynerg\w+', 'a stock word'),
    (r'\bparadigm\w*', 'a stock word'),
    (r'\bleverag(e|es|ed|ing)\b', 'a stock word (say "use")'),
    (r'\butili[sz](e|es|ed|ing)\b', 'a stock word (say "use")'),
    (r'\bstreamlin(e|es|ed|ing)\b', 'a stock word'),
    (r'\bthe (real|bigger|deeper) (story|question|problem|issue|win|lesson)\b', 'a teaser phrase'),
    (r"\bthe (kicker|twist|upshot|punchline)\b|\bthe catch( is\b|:|\?)", 'a teaser phrase'),
    (r'\bthe (good|bad) news( is\b|:)', 'a teaser phrase'),
    (r'\bthe key (insight|takeaway|lesson)\b', 'a teaser phrase'),
    (r'\b(one|a|another|a big|the one|the real) (trap|catch|twist|gotcha|surprise|wrinkle|snag|kicker|subtlety)\s*:',
     'a teaser before a colon'),
    (r'\b(plot twist|spoiler alert|make no mistake|let that sink in|long story short|simply put|at its core)\b',
     'stock filler'),
    (r'\bin short\s*[,:]', 'stock filler'),
    (r'\bnot (just|only|merely|simply) (about )?[^.?!]{1,60}\bbut\b', 'a "not just X but Y" construction'),
    (r"\b(isn['’]t|aren['’]t|wasn['’]t|is not|are not)\b[^.?!]{1,50}[,;–—]\s*(it|they|that|this)(['’]s|['’]re| is| are)\b"
     r'(?! (why|because)\b)',
     'an "it isn\'t X, it\'s Y" construction'),
    (r'\b\d+\s+slides?\b', 'a count about the readout'),
    (r'\b(calls?|decisions?|questions?|choices?) (are|is) yours\b', 'a count about the readout'),
    (r'\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten|several|a few) '
     r'(calls|decisions|questions|choices) for you\b', 'a count about the readout'),
    # A count of two or more takes a plural verb, so "the installer waits for you" is never the counted subject.
    (TODO_COUNT + TODO_GAP + r'{0,3}?(?:also |still )?(?:need|await) your ' + TODO_ASK, "a count of the reader's to-do list"),
    (TODO_COUNT + TODO_GAP + r'{0,4}?(?:also |still )?(?:wait|are waiting|are still waiting) (?:for|on) (?:you\b|your ' + TODO_ASK + ')',
     "a count of the reader's to-do list"),
    (r'\b(decision|question|call|choice) \d+ (of|/) \d+\b', 'a tally of decisions'),
    (r'\bresearched (over|for) (\d+|a|an|one|two|three|several)\b', 'a count about the work'),
    (r'\b(hours?|days?) of research\b', 'a count about the work'),
)

PROBE = (r"""
(async () => {
  await document.fonts.ready;
  const doc = document.documentElement, width = doc.clientWidth;
  const slides = [...document.querySelectorAll('.slide')];
  const main = document.querySelector('main, [role="main"]');
  const accessible = el => el && !el.closest('[inert], [aria-hidden="true" i]')
    && el.checkVisibility({checkVisibilityCSS: true});
  const visiblyPresent = el => {
    if (!el.checkVisibility({checkVisibilityCSS: true})) return false;
    let opacity = 1;
    for (let parent = el; parent; parent = parent.parentElement) opacity *= +getComputedStyle(parent).opacity;
    return opacity > 0.1;
  };
  // A sample in a figure, or the exact text to approve, is not the slide's own prose. The author has to
  // mark it, and deck_notes says how much was left out. Marked elements leave the page while the slide's
  // wording is read, so nothing can count them by accident.
  const EXACT = 'blockquote[data-exact], figure [data-exact]';
  const contentFaults = [];
  if (slides.length && !accessible(main)) contentFaults.push('the report main landmark is hidden or unavailable to assistive technology.');
  for (const [i, slide] of slides.entries()) {
    const heads = [...slide.querySelectorAll('h1, h2, [role="heading"]')].filter(h => !h.closest(EXACT));
    if (!main?.contains(slide) || !accessible(slide) || !heads.some(h => accessible(h) && h.textContent.trim())) {
      contentFaults.push(`slide ${i + 1}: put an accessible heading and slide inside the visible report landmark.`);
    } else if (!visiblyPresent(slide) || !heads.some(visiblyPresent)) {
      contentFaults.push(`slide ${i + 1}: the slide or its heading is hidden or nearly transparent.`);
    }
  }
  for (const frame of document.querySelectorAll('.diagram.wide .frame')) {
    if (frame.scrollWidth > frame.clientWidth + 1 && (!accessible(frame) || frame.tabIndex < 0
        || !(frame.getAttribute('aria-label')?.trim() || frame.getAttribute('aria-labelledby')?.trim()))) {
      contentFaults.push('a scrolling wide diagram needs a keyboard-focusable frame with an accessible name.');
    }
  }
  const BLOCKS = 'h1, h2, h3, p, li, td, th, dt, dd, figcaption, .name, .flag, .cost';
  const CARDS = '.opt, .option, .panel, .row';
  const textWithout = (el, selector) => {
    const copy = el.cloneNode(true);
    for (const match of copy.querySelectorAll(selector)) match.remove();
    return copy.textContent.replace(/\s+/g, ' ').trim();
  };
  const slideOf = el => slides.findIndex(s => s.contains(el)) + 1;
  const say = el => {
    const name = (el.getAttribute('class') || '').trim(), cls = name ? '.' + name.split(/\s+/).join('.') : '';  // an SVG element's className is not a string
    return '<' + el.tagName.toLowerCase() + cls + '> ' + JSON.stringify((el.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 60));
  };
  const clipped = el => {
    for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
      if (getComputedStyle(p).overflowX !== 'visible' && p.getBoundingClientRect().right <= width + 1) return true;
    }
    return false;
  };
  const wide = [];
  for (const el of document.body.querySelectorAll('*')) {
    if (el.closest('svg')) continue;
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) continue;
    if (r.right > width + 1 || r.left < -1) wide.push(el);
  }
  const deepest = wide.filter(el => !wide.some(o => o !== el && el.contains(o)));
  // Text can run off the screen inside a box that fits it, where a slide clips its overflow.
  // textRects: the boxes of an element's own words, leaving out tags and text hidden from sight in a 1 px box.
  const textRects = (el, skip) => {
    const rects = [], walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      const parent = node.parentElement, box = parent.getBoundingClientRect();
      if (!node.textContent.trim() || box.width <= 2 || box.height <= 2 || (skip && parent.closest(skip))) continue;
      const range = document.createRange(); range.selectNodeContents(node);
      for (const r of range.getClientRects()) if (r.width > 1) rects.push(r);
    }
    return rects;
  };
  const cut = [];
  for (const el of document.querySelectorAll('.slide :is(h1, h2, h3, p, li, td, th, dd, dt, figcaption, .big, .name, b)')) {
    if (el.closest('svg, thead') || wide.includes(el)) continue;
    if (textRects(el).some(r => r.right > width + 1 || r.left < -1)) cut.push(el);
  }
  const chartText = [];
  for (const t of document.querySelectorAll('svg:not(.dg) text')) {  // a diagram's text is checked with the diagram
    const box = (t.closest('.chart') || t.closest('svg')).getBoundingClientRect(), r = t.getBoundingClientRect();
    if (r.width && (r.left < box.left - 1 || r.right > box.right + 1 || r.right > width + 1)) chartText.push({ slide: slideOf(t), what: say(t) });
  }
  const external = [];
  const ok = u => !u || /^(?:data:|#|blob:)/i.test(u.trim());
  const full = u => { try { return new URL(u, location.href).href; } catch (e) { return u; } };
  for (const el of document.querySelectorAll('[src], [poster], link[href], object[data], svg [href], svg [xlink\\:href], [ping]')) {
    for (const attr of ['src', 'poster', 'href', 'xlink:href', 'data']) {
      const u = el.getAttribute(attr);
      if (!ok(u) && !el.matches('a[href]')) external.push(u);
    }
    for (const u of (el.getAttribute('ping') || '').split(/\s+/)) if (u) external.push(u);
  }
  // srcset as browsers read it: a URL runs to the next space (a data: URI holds commas of its own),
  // then its descriptors run to the next comma.
  const candidates = value => {
    const urls = [];
    for (let i = 0; i < value.length;) {
      while (i < value.length && /[\s,]/.test(value[i])) i++;
      let j = i;
      while (j < value.length && !/\s/.test(value[j])) j++;
      const token = value.slice(i, j), url = token.replace(/,+$/, '');
      if (url) urls.push(url);
      if (token === url) while (j < value.length && value[j] !== ',') j++;
      i = j;
    }
    return urls;
  };
  for (const el of document.querySelectorAll('img[srcset], source[srcset]')) {
    for (const u of candidates(el.getAttribute('srcset'))) if (!ok(u)) external.push(u);
  }
  for (const el of document.querySelectorAll('[style], [fill], [stroke], [filter], [mask], [clip-path], [marker-start], [marker-mid], [marker-end]')) {
    for (const attr of el.attributes) {
      for (const m of attr.value.matchAll(/url\(\s*['"]?([^'")]+)/gi)) if (!ok(m[1])) external.push(m[1]);
    }
  }
  // Whatever the markup, anything the page fetched shows up here.
  for (const entry of performance.getEntriesByType('resource')) if (!ok(entry.name) && entry.name !== location.href) external.push(entry.name);
  for (const s of document.querySelectorAll('style')) {
    for (const m of s.textContent.matchAll(/url\(\s*['"]?([^'")]+)/gi)) if (!ok(m[1])) external.push(m[1]);
    for (const m of s.textContent.matchAll(/@import\s+['"]([^'"]+)/gi)) if (!ok(m[1])) external.push(m[1]);
  }
  const ids = new Set(), duplicates = new Set(), links = [];
  for (const el of document.querySelectorAll('[id]')) {
    if (ids.has(el.id)) duplicates.add(el.id);
    ids.add(el.id);
  }
  for (const a of document.querySelectorAll('a[href]')) {
    const href = a.getAttribute('href').trim();
    if (!a.textContent.trim() && !a.getAttribute('aria-label')?.trim() && !a.querySelector('img[alt]:not([alt=""])')) links.push('an unnamed link');
    if (/^https?:\/\//i.test(href)) continue;
    let target = '';
    if (href.startsWith('#')) {
      try { target = decodeURIComponent(href.slice(1)); } catch {}
      if (target && ids.has(target)) continue;
    }
    links.push(href || '(empty href)');
  }
  let contrast = null;
  const accent = getComputedStyle(doc).getPropertyValue('--accent').trim();
  if (accent) {
    const c = document.createElement('canvas'); c.width = c.height = 1;
    const x = c.getContext('2d', { willReadFrequently: true }); x.fillStyle = '#000'; x.fillStyle = accent; x.fillRect(0, 0, 1, 1);
    const lin = v => { v /= 255; return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    const d = x.getImageData(0, 0, 1, 1).data;
    contrast = 1.05 / (0.2126 * lin(d[0]) + 0.7152 * lin(d[1]) + 0.0722 * lin(d[2]) + 0.05);
  }
  const lines = h => {  // from the first word's top to the last word's bottom: a tag is not a line, nor is a stretched box
    const rects = textRects(h, '.tag'), style = getComputedStyle(h);
    if (!rects.length) return 0;
    const span = Math.max(...rects.map(r => r.bottom)) - Math.min(...rects.map(r => r.top));
    return Math.max(1, Math.round(span / (parseFloat(style.lineHeight) || parseFloat(style.fontSize) * 1.2)));
  };
  const bar = document.querySelector('.bar');
  // Diagrams. A connector is slanted when a straight run is neither level nor upright, or a curve is more than a
  // rounded corner. Sizes are as rendered: the font size times how far the viewBox is scaled.
  const slanted = el => {
    const num = n => parseFloat(el.getAttribute(n)) || 0;
    if (el.tagName.toLowerCase() === 'line') return Math.abs(num('x1') - num('x2')) > 1 && Math.abs(num('y1') - num('y2')) > 1;
    const per = { M: 2, L: 2, H: 1, V: 1, Q: 4, C: 6, S: 4, T: 2, A: 7 };
    let x = 0, y = 0, sx = 0, sy = 0;
    for (const m of (el.getAttribute('d') || '').matchAll(/([MLHVQCSTAZ])([^MLHVQCSTAZ]*)/gi)) {
      const C = m[1].toUpperCase(), rel = m[1] !== C, n = (m[2].match(/-?\d*\.?\d+(?:e[-+]?\d+)?/gi) || []).map(Number);
      if (C === 'Z') { x = sx; y = sy; continue; }
      for (let i = 0; i + per[C] <= n.length; i += per[C]) {
        let nx = x, ny = y;
        if (C === 'H') nx = (rel ? x : 0) + n[i];
        else if (C === 'V') ny = (rel ? y : 0) + n[i];
        else { nx = (rel ? x : 0) + n[i + per[C] - 2]; ny = (rel ? y : 0) + n[i + per[C] - 1]; }
        const dx = Math.abs(nx - x), dy = Math.abs(ny - y);
        if (C === 'M' && i === 0) { sx = nx; sy = ny; }
        else if ((C === 'M' || C === 'L') && dx > 1 && dy > 1) return true;
        else if ('QCSTA'.includes(C) && Math.max(dx, dy) > 24) return true;
        x = nx; y = ny;
      }
    }
    return false;
  };
  const diagrams = [...document.querySelectorAll('svg.dg')].map(svg => {
    const box = svg.getBoundingClientRect(), view = svg.viewBox.baseVal, scale = view && view.width ? box.width / view.width : 1;
    const texts = [...svg.querySelectorAll('text')].filter(t => t.textContent.trim());
    const rects = texts.map(t => t.getBoundingClientRect());
    const sizes = texts.map(t => parseFloat(getComputedStyle(t).fontSize) * scale);
    const homes = [...svg.querySelectorAll('.box')].map(b => b.getBoundingClientRect());
    const title = svg.querySelector(':scope > title'), desc = svg.querySelector(':scope > desc');
    const overlaps = [];
    rects.forEach((a, i) => rects.forEach((b, j) => {
      if (j > i && Math.min(a.right, b.right) - Math.max(a.left, b.left) > 2 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 2) overlaps.push(say(texts[i]) + ' and ' + say(texts[j]));
    }));
    const spills = texts.filter((t, i) => {
      const r = rects[i], cx = (r.left + r.right) / 2, cy = (r.top + r.bottom) / 2;
      const home = homes.filter(b => cx > b.left && cx < b.right && cy > b.top && cy < b.bottom).sort((a, b) => a.width * a.height - b.width * b.height)[0];
      return home && (r.left < home.left + 2 || r.right > home.right - 2);
    });
    return {
      slide: slideOf(svg), smallest: sizes.length ? Math.min(...sizes) : null,
      small: texts.filter((t, i) => sizes[i] < MIN_TEXT - 0.05).slice(0, 3).map(say),
      outside: texts.filter((t, i) => rects[i].left < box.left - 1 || rects[i].right > box.right + 1 || rects[i].top < box.top - 1 || rects[i].bottom > box.bottom + 1).slice(0, 4).map(say),
      overlaps: overlaps.slice(0, 4), spills: spills.slice(0, 4).map(say),
      named: svg.getAttribute('role') === 'img' && !!title?.textContent.trim() && !!desc?.textContent.trim()
        && !!title.id && !!desc.id && svg.getAttribute('aria-labelledby')?.split(/\s+/).includes(title.id)
        && (svg.getAttribute('aria-describedby') || svg.getAttribute('aria-labelledby'))?.split(/\s+/).includes(desc.id),
      boxes: homes.length, slanted: [...svg.querySelectorAll('.edge')].filter(slanted).length,
    };
  });
  const marked = [...document.querySelectorAll(EXACT)].filter(e => !e.parentElement.closest(EXACT));
  const wordsIn = el => {  // every word, whether or not this width shows it
    let n = 0;
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let node = walker.nextNode(); node; node = walker.nextNode())
      if (!node.parentElement.closest('script, style, title, desc')) n += (node.textContent.match(/\S*[\p{L}\p{N}]\S*/gu) || []).length;
    return n;
  };
  const seen = slides.map((s, i) => ({
    n: i + 1, top: s.offsetTop, height: s.offsetHeight, text: s.innerText,
    exactWords: marked.filter(e => s.contains(e)).reduce((n, e) => n + wordsIn(e), 0),
    unusedMarks: [...s.querySelectorAll('[data-exact]')].filter(e => !e.closest(EXACT)).map(say),
    decision: !!s.querySelector('.decision'), sources: !!s.querySelector('.src'), answer: s.classList.contains('s-answer'),
    figure: !!s.querySelector('figure:not(:empty), svg.dg, .chart svg'),
    flows: [...s.querySelectorAll('figure[data-flow]')].map(figure =>
      [...figure.querySelectorAll('.edge[data-step]')].map(edge => edge.getAttribute('data-step'))),
    ids: [...s.querySelectorAll('.decision[data-id]')].map(d => d.getAttribute('data-id').trim()),
    lines: Math.max(0, ...[...s.querySelectorAll('h1, h2')].filter(h => !h.closest(EXACT)).map(lines)),
  }));
  const holes = marked.map(e => { const hole = document.createComment(''); e.replaceWith(hole); return hole; });
  let wording;
  try {
    wording = slides.map(s => ({
      own: s.innerText,
      subtitles: [...s.querySelectorAll('h3:not(.option h3), h4, h5, h6, .subtitle, .sub:not(svg *), .kicker, .eyebrow, .meta, .reader-question')].length,
      // Option names and costs are fields of the decision, not paragraphs.
      paragraphs: [...s.querySelectorAll('p, .say:not(p)')].filter(p =>
        !p.matches('.option .costs, .reader-question') && !p.querySelector('p')).map(p => textWithout(p, '.tag')),
      headlines: [...s.querySelectorAll('h1, h2')].map(h => h.innerText.trim().replace(/\s+/g, ' ')),
      // Blocks of running text, outermost first, for sentence length and what a line starts with.
      // lead is false for a table cell after the first, where a column of ids may follow its heading.
      blocks: [...s.querySelectorAll(BLOCKS)].filter(b => !b.closest('svg') && !b.parentElement.closest(BLOCKS))
        .map(b => ({ text: b.innerText.trim(), head: /^H[12]$/.test(b.tagName),
                     lead: !b.matches('td, th') || !b.previousElementSibling })),
      cards: [...s.querySelectorAll(CARDS)].filter(c => !c.parentElement.closest(CARDS))
        .map(c => ({ what: say(c), text: c.innerText })),
      // Each table's columns, header first, for a column of quoted fragments. q: the cell is mostly a <q> or <blockquote>.
      tables: [...s.querySelectorAll('table')].filter(t => !t.closest('svg')).map(t => {
        const cols = [];
        for (const row of t.rows) { let i = 0; for (const c of row.cells) {
          const text = c.innerText.trim(), qs = [...c.querySelectorAll('q, blockquote')].map(q => q.innerText.trim()).join(' ');
          (cols[i] = cols[i] || []).push({ text, head: !!c.closest('thead') || (row.rowIndex === 0 && [...row.cells].every(x => x.tagName === 'TH')),
                                          q: qs.length > 0 && qs.length >= 0.6 * text.length });
          i += c.colSpan || 1;  // a cell spanning columns pushes the next one along
        } }
        return cols.map(cells => ({ head: cells.filter(c => c.head).map(c => c.text).join(' '), cells: cells.filter(c => !c.head) }));
      }),
      // Words in table cells, which count toward the slide's limit like any other running text.
      tableWords: [...s.querySelectorAll('td, th')].filter(c => !c.closest('svg') && !c.parentElement.closest('td, th'))
        .reduce((n, c) => n + (c.innerText.match(/[^\s]*[\p{L}\p{N}][^\s]*/gu) || []).length, 0),
      // Status tags and the names of linked sources are labels. What a source entry says about itself still counts.
      prose: [...s.querySelectorAll('p, li, dd, figcaption, caption, .say:not(:has(p))')].filter(b => !b.closest('svg, td, th') && !b.parentElement.closest('p, li, dd, figcaption, caption'))
        .map(b => textWithout(b, b.closest('.src') ? '.tag, a' : '.tag, .src a')),
    }));
  } finally {
    holes.forEach((hole, i) => hole.replaceWith(marked[i]));
  }
  // The same look at the page as the browser reads it, templates and framed pages included.
  const exits = {events: [], scripts: [], refresh: false};
  const lookForExits = root => {
    for (const el of root.querySelectorAll('*')) {
      const tag = el.localName;
      for (const name of el.getAttributeNames()) if (/^on[a-z]+$/i.test(name)) exits.events.push([tag, name]);
      if (tag === 'script') exits.scripts.push([el.getAttribute('type') || '', el.textContent]);
      if (tag === 'meta' && /^\s*refresh\s*$/i.test(el.getAttribute('http-equiv') || '')) exits.refresh = true;
      if (el.content instanceof DocumentFragment) lookForExits(el.content);
      if (el.srcdoc) lookForExits(new DOMParser().parseFromString(el.srcdoc, 'text/html'));
    }
  };
  lookForExits(document);
  return {
    diagrams, exits,
    width, window: window.innerHeight, scrolls: doc.scrollWidth > width + 1, scrollWidth: doc.scrollWidth,
    wide: deepest.filter(el => doc.scrollWidth > width + 1 || clipped(el)).slice(0, 8).map(el => ({ slide: slideOf(el), what: say(el) })),
    chartText: chartText.slice(0, 8),
    cut: cut.slice(0, 8).map(el => ({ slide: slideOf(el), what: say(el) })),
    marked: marked.length,
    samples: document.querySelectorAll('[data-sample]').length,
    external: [...new Set(external.map(full))],
    duplicates: [...duplicates],
    links: [...new Set(links)],
    contentFaults,
    accent, contrast,
    title: document.title.trim(),
    barText: bar ? bar.innerText.trim() : '',
    hasTheme: !!document.getElementById('theme'),
    reportId: document.querySelector('main')?.getAttribute('data-report-id') || '',
    decisions: [...document.querySelectorAll('.decision')].map(d => ({
      slide: slideOf(d), id: d.getAttribute('data-id') || '',
      anchor: (d.closest('.slide') || {}).id || '',
      options: d.querySelectorAll(':scope > .option').length,
      recommended: d.querySelectorAll(':scope > .option.rec').length,
      costed: [...d.querySelectorAll(':scope > .option')].filter(o => o.querySelector('.costs')?.textContent.trim()).length,
      copyable: [...d.querySelectorAll(':scope > .option')].filter(o => {
        const buttons = o.querySelectorAll('button.copy-answer[type="button"]');
        const button = buttons[0];
        return buttons.length === 1 && !button.disabled && button.tabIndex === 0 && visiblyPresent(button) && accessible(button)
          && button.textContent.trim() && button.getBoundingClientRect().width > 0;
      }).length,
    })),
    slides: slides.map((s, i) => ({ ...seen[i], ...wording[i] })),
  };
})()
""").replace('MIN_TEXT', str(MIN_DIAGRAM_TEXT))

THEME_PROBE = r"""
(() => {
  const root = document.documentElement, btn = document.getElementById('theme');
  const paper = () => getComputedStyle(document.body).backgroundColor;
  const before = paper(); btn.click(); const after = paper(); btn.click(); const back = paper();
  root.removeAttribute('data-theme');
  try { localStorage.removeItem('readout-theme'); } catch (e) {}
  return { switches: before !== after, returns: before === back };
})()
"""


FOCUS_SETUP = r"""
(() => {
  const main = document.querySelector('main, [role="main"]');
  const skip = [...document.querySelectorAll('a[href^="#"]')].find(a => {
    if (!main || main.contains(a)) return false;
    const target = document.getElementById(a.hash.slice(1));
    return target && (target === main || main.contains(target));
  });
  window.__readoutFocus = () => {
    const el = document.activeElement;
    return {skip: el === skip, theme: el?.id === 'theme'};
  };
  return true;
})()
"""

class CheckError(Exception):
    """The check itself could not run; nothing is known about the readout."""


def normalise(text):
    return re.sub(r'\s+', ' ', re.sub(r"[^a-z0-9 ]", '', text.lower().replace('&', ' and '))).strip()


def words(text):
    return [w for w in text.split() if re.search(r'[^\W_]', w)]


def sentences(text):
    """A block's sentences: split at a full stop, question or exclamation mark, a line break or a middle dot."""
    return [s for s in re.split(r'(?<=[.!?])\s+|(?<=[.!?]["”’)])\s+(?=[A-Z“"])|\s*\n\s*|\s+·\s+', text) if s.strip()]


def leading_code(text, ids=()):
    match = CODE.match(text.strip())
    if not match or EVERYDAY_CODES.match(match.group(1)) or match.group(1) in ids:
        return None
    return match.group(1)


def shorten(text, size=60):
    text = re.sub(r'\s+', ' ', text).strip()
    return text if len(text) <= size else text[:size - 1].rstrip() + '…'


def plain_findings(slide):
    """Codes before their meaning, long sentences and crowded cards."""
    found, where, ids = [], f"slide {slide['n']}", set(slide.get('ids', ()))
    for block in slide.get('blocks', ()):
        lines = [l for l in block['text'].split('\n') if l.strip()]
        for line in lines if block['lead'] else []:
            code = leading_code(line, ids)
            if code:
                kind = 'headline' if block['head'] else 'line'
                found.append(f'{where}: the {kind} "{shorten(line)}" starts with the code {code}. Say what it is '
                             'in words first; the code may follow in small text (class "ref").')
                break
        for sentence in [] if slide.get('sources') else sentences(block['text']):  # sources list paths and commits
            n = len(words(sentence))
            if n > MAX_SENTENCE_WORDS:
                found.append(f'{where}: a sentence of {n} words: "{shorten(sentence)}". '
                             f'Split it; about {MAX_SENTENCE_WORDS} is the most.')
    for card in slide.get('cards', ()):
        n = len(words(card['text']))
        if n > MAX_CARD_WORDS:
            found.append(f"{where}: a card of {n} words: {card['what']}. "
                         f'Cut it to about {MAX_CARD_WORDS - 10}, or make it a slide of its own.')
    return found


def fragment(cell):
    """True for a cell that is a short quote and little else: evidence for the writer, not news for the reader."""
    if cell.get('q'):
        return len(words(cell['text'])) <= MAX_FRAGMENT_WORDS + MAX_ATTRIBUTION_WORDS
    match = QUOTED.match(cell['text'].strip())
    return bool(match) and len(words(match['quote'])) <= MAX_FRAGMENT_WORDS \
        and len(words(match['rest'])) <= MAX_ATTRIBUTION_WORDS


def filler_findings(slide):
    """A table column of quoted fragments, and text that points at the layout. The sources slide is exempt."""
    if slide.get('sources'):
        return []
    found, where = [], f"slide {slide['n']}"
    for table in slide.get('tables', ()):
        for column in table:
            cells = [c for c in column['cells'] if c['text'].strip()]
            quoted = sum(map(fragment, cells))
            if len(cells) >= 2 and quoted * 2 > len(cells) and EVIDENCE_HEADING.search(column['head']):
                found.append(f'{where}: the table column "{shorten(column["head"], 40)}" is mostly short quotes ({quoted} of {len(cells)} '
                             'cells). Cut it: where a claim comes from goes in a tag or on the Sources slide, and '
                             'a quote whose exact words matter goes in the text as a full sentence.')
    has = {'table': any(slide.get('tables', ())), 'cards': bool(slide.get('cards'))}
    patterns = LAYOUT_PATTERNS + tuple(pattern for part, pattern in LAYOUT_PARTS if has[part])
    for text in slide.get('prose', ()):
        for pattern in patterns:
            match = re.search(pattern, text, re.I)
            if match:
                found.append(f'{where}: "{shorten(text)}" points at the layout ("{match.group(0)}"). '
                             'Say the thing itself, so the reader does not map the text back to the slide.')
                break
    return found


def count_led(head):
    """The count a headline leads with ("Five" in "Five rules now lag ..."), or None. A measure is not a count:
    "26 of the 48 minutes ...", "48-minute builds ...", "2026 ...", "23 Nov ..." and "$90 a month ..." pass."""
    match = COUNT_LED.match(head)
    if not match:
        return None
    number, rest = match.group(1), match.group(2).split()
    if re.fullmatch(r'(19|20)\d\d', number) or (rest and re.fullmatch(MONTHS + r'\W*', rest[0], re.I)):
        return None
    if any(re.fullmatch(rf'{UNITS}\W*', word, re.I) for word in rest[:2]):
        return None
    if PROPORTION.match(' '.join(rest)) or STATUS.match(f"{number} {' '.join(rest[:1])}"):
        return None
    return number


def slogan(head, ids=()):
    """Why a headline reads as a slogan and not a sentence, or None."""
    body = head
    for own in ids:  # a decision's own id may lead its question: "D41: Should ..."
        body = re.sub(rf'^\s*{re.escape(own)}\s*:\s*', '', body)
    count = len(words(body))
    if count < MIN_HEADLINE_WORDS:
        return f'is {count} word(s): too short to say what you found'
    if re.search(r'[.!?]["”’)]?\s+\S', body):
        return 'is more than one sentence'
    if re.search(r'\w:\s+\S|\s[–—-]\s+\S', body):
        return 'sets up a punchline with a colon or a dash'
    if body.rstrip().endswith(('!', '…', '...')):
        return 'ends on an exclamation mark or an ellipsis'
    long_words = [w for w in words(body) if len(re.sub(r'\W', '', w)) > 3]
    if len(long_words) >= 4 and all(w.lstrip('"“‘\'(')[:1].isupper() for w in long_words):
        return 'is in Title Case'
    return None


def tallies(text):
    """Counts of work items in the text. "The two changes" names things the reader knows; "five stale rules" tallies."""
    found = []
    for m in TALLY.finditer(text):
        said, before, after = m.group(0), text[:m.start()], text[m.end():]
        if re.search(r'\b(the|these|those)\s+$', before, re.I):
            continue
        # A year, a date, a status code, or a number that belongs to a name ("Postgres 16 fixes the lock bug"):
        # there the last word is a verb or the number is a label, and nothing is being counted.
        if re.match(r'(19|20)\d\d\b', said) or re.search(rf'\b{MONTHS}\b', said, re.I) or STATUS.match(said):
            continue
        named = LABEL.search(before) or re.search(r'(?<=[a-z,;] )[A-Z][\w.+-]*\s+$', before)
        verb = (re.fullmatch(rf'\d+ {VERB_LIKE}', said, re.I)
                and re.match(r'\s+(the|a|an|its|their|our|every|each)\b', after))
        if said[0].isdigit() and (named or verb):
            continue
        found.append(m)
    return found


def headline_findings(slide):
    """A headline states the finding in a plain sentence: no label, summary, count, contrast, slogan or question."""
    found, where = [], f"slide {slide['n']}"
    if not slide['headlines']:
        found.append(f'{where}: no headline. Every slide states its point in an h1 or h2.')
    for head in slide['headlines']:
        plain, said = normalise(head), f'{where}: headline "{head}"'
        label = plain in LABEL_HEADLINES or (len(plain.split()) < 3 and not slide.get('sources'))
        if label:
            found.append(f'{said} is a label. State the finding instead.')
        for pattern, why in HEADLINE_PATTERNS:
            if re.search(pattern, head, re.I):
                found.append(f'{said} is {why}. Cut the slide or state a finding.')
                break
        if head.endswith('?') and not slide.get('decision'):
            found.append(f'{said} is a question on a slide with no decision card. State the answer.')
        if slide.get('sources') or label:
            continue
        number, tally = count_led(head), next(iter(tallies(head)), None)
        if number:
            found.append(f'{said} leads with a count ("{number}"). Say what is wrong or what you found; a number '
                         'belongs in a headline only when the decision turns on it.')
        elif tally:
            found.append(f'{said} counts work items ("{tally.group(0)}"). Say what they mean for the reader instead.')
        for pattern in CONTRAST_HEADLINE:
            match = re.search(pattern, head, re.I)
            if match:
                found.append(f'{said} is built on a contrast ("{match.group(0).strip()}"). State what is true in a '
                             'plain sentence; what it is not goes in the text, if it matters.')
                break
        why = slogan(head, slide.get('ids', ()))
        if why:
            found.append(f'{said} {why}. Write the finding as one full sentence.')
    return found


def explaining_findings(slide):
    """A slide that runs long, a headline with nothing under it, a pile of tallies, clipped sentences, a rhetorical question."""
    if 'prose' not in slide:
        return []
    found, where = [], f"slide {slide['n']}"
    spoken = [sentences(block) for block in slide['prose']]
    limit = MAX_WORDS_BESIDE_FIGURE if slide.get('figure') else MAX_PARAGRAPH_WORDS
    for paragraph in slide.get('paragraphs', ()):
        size = len(words(paragraph))
        if size > limit:
            found.append(f'{where}: {size} words in a paragraph (the limit is {limit}). Keep the consequence '
                         'and move a separate finding to its own slide.')
    running = sum(len(words(block)) for block in slide['prose']) + slide.get('tableWords', 0)
    if running > MAX_SLIDE_WORDS:
        found.append(f'{where}: {running} words of text (the limit is {MAX_SLIDE_WORDS}). '
                     'Split the comparison or show the relationship in a figure.')
    if slide.get('sources'):
        return found
    if not running and not (slide.get('figure') or slide.get('exactWords') or slide.get('decision') or slide.get('answer')):
        found.append(f'{where}: the headline stands alone. Add its evidence or fold it into another slide.')
    counted = [m.group(0) for m in tallies(slide.get('own', slide['text']))]
    if len(counted) > MAX_TALLIES:
        found.append(f"{where}: counts work items {len(counted)} times ({', '.join(counted[:4])}). A tally explains "
                     'nothing: say what the problem is, and keep a number only where a decision turns on it.')
    for block, prose in zip(spoken, slide['prose']):
        if ' · ' in prose and not re.search(r'[.!?]\s', prose):  # items set apart by middle dots are a list
            continue
        short = [len(words(s)) <= 3 for s in block]
        if any(a and b for a, b in zip(short, short[1:])):
            found.append(f'{where}: "{shorten(" ".join(block))}" runs clipped sentences together for effect. '
                         'Join them into one sentence that says how they connect.')
            break
    if not slide.get('decision'):
        for block in spoken:
            asked = [s for s in block if s.rstrip().endswith('?')]  # a quoted question ends in its quote mark
            if asked:
                found.append(f'{where}: "{shorten(asked[0])}" is a question the reader cannot answer. State it.')
                break
    return found


def copy_findings(slides):
    """Wording a pattern can catch. Takes the probe's slides; returns 'slide N: ...' strings."""
    found = []
    for slide in slides:
        where = f"slide {slide['n']}"
        found += plain_findings(slide) + filler_findings(slide) + headline_findings(slide) + explaining_findings(slide)
        for pattern, why in TEXT_PATTERNS:
            match = re.search(pattern, slide.get('own', slide['text']), re.I)
            if match:
                found.append(f'{where}: "{match.group(0)}" is {why}. Cut it.')
    return found


def diagram_findings(probe, label):
    """What depends on the size a diagram is drawn at: text too small, off the drawing, overlapping or spilling."""
    found = []
    for d in probe.get('diagrams', ()):
        where = f"{label}: slide {d['slide']}: the diagram"
        if d['small']:
            found.append(f"{where}'s text renders at {d['smallest']:.1f} px ({d['small'][0]}); {MIN_DIAGRAM_TEXT} px "
                         'is the least a reader can take in. Use a narrower viewBox or larger text, or class "wide" '
                         'with a frame so it scrolls on a phone.')
        for kind, why in (('outside', 'has text outside the drawing'), ('overlaps', 'has text on top of other text'),
                          ('spills', 'has a label wider than its box')):
            for what in d[kind]:
                found.append(f'{where} {why}: {what}')
    return found


def diagram_document_findings(probe):
    """What is true of a diagram at any size."""
    found = []
    for d in probe.get('diagrams', ()):
        where = f"slide {d['slide']}: the diagram"
        if not d['named']:
            found.append(f'{where} needs role="img", a <title> and a <desc> that says what it shows, for a reader '
                         'who cannot see it.')
        if d['slanted']:
            found.append(f"{where} has {d['slanted']} slanted or curved connector(s). Connectors run level or "
                         'upright, with a small rounded corner where they turn.')
        if d['boxes'] > MAX_DIAGRAM_BOXES:
            found.append(f"{where} has {d['boxes']} boxes; {MAX_DIAGRAM_BOXES} is the most a reader takes in. "
                         'Merge boxes that always go together, or split it into an overview and a detail.')
    return found


def deck_notes(probe):
    """Not failures: things to look at again."""
    notes, slides = [], probe['slides']
    for slide in slides:
        where = f"slide {slide['n']}"
        if slide.get('exactWords'):
            notes.append(f"{where} leaves {slide['exactWords']} word(s) marked data-exact out of the limits. "
                         'Make sure none of them is your own prose.')
        for what in slide.get('unusedMarks', ()):
            notes.append(f'{where}: data-exact does nothing on {what}. Put it on a <blockquote>, or inside a <figure> '
                         'on the element that holds the samples.')
        if not (slide.get('figure') or slide.get('decision') or slide.get('sources')):
            arrows = len(ARROW.findall(slide.get('own', slide['text'])))
            if arrows >= 2 or any(len(THEN.findall(p)) >= 2 for p in slide.get('prose', ())):
                notes.append(f'{where} describes a flow in words. Would a diagram make it clearer?')
        for table in slide.get('tables', ()):
            if len(table) > MAX_TABLE_SIDE or any(len(column['cells']) > MAX_TABLE_SIDE for column in table):
                notes.append(f'{where} has a large table. Consider splitting it and repeating the headings.')
    if not notes and len(slides) >= 4 and not any(s.get('figure') for s in slides):
        notes.append('no slide has a diagram or a chart. Look for a comparison or a journey worth drawing, '
                     'and keep the words where they read faster.')
    return notes


def render_findings(probe, label, desktop=False):
    found = [f'{label}: {fault}' for fault in probe.get('contentFaults', [])]
    if desktop:
        for slide in probe['slides']:
            if slide.get('lines', 0) > MAX_HEADLINE_LINES:
                found.append(f"{label}: slide {slide['n']}: the headline takes {slide['lines']} lines; "
                             f'{MAX_HEADLINE_LINES} is the most. Shorten it.')
    if probe['scrolls']:
        found.append(f"{label}: the page scrolls sideways ({probe['scrollWidth']} px of content in "
                     f"{probe['width']} px).")
    for item in probe['wide']:
        found.append(f"{label}: slide {item['slide']}: wider than the screen: {item['what']}")
    for item in probe['cut']:
        found.append(f"{label}: slide {item['slide']}: text runs off the screen: {item['what']}")
    for item in probe['chartText']:
        found.append(f"{label}: slide {item['slide']}: chart label cut off: {item['what']}. "
                     'Shorten it or anchor it at the end.')
    return found + diagram_findings(probe, label)


def tall_slides(probe):
    """Not failures: a slide may need the room, but one that holds two points should be split."""
    return [f"slide {s['n']} is {s['height']} px tall in a {probe['window']} px window at 1280 px. "
            'Split it if it makes two points; leave it if it makes one.' for s in probe['slides'] if s['height'] > probe['window'] + 8]


def document_findings(probe):
    """Checks that do not depend on the size or the colour scheme."""
    found = []
    if not probe['slides']:
        return ['no slides: the page has no element with class "slide".']
    for slide in probe['slides']:
        where = f"slide {slide['n']}"
        if len(slide['headlines']) != 1 or not slide['headlines'][0]:
            found.append(f'{where}: use exactly one title, in an h1 or h2.')
        if slide.get('subtitles'):
            found.append(f'{where}: remove the subtitle or label. Make the title carry the finding.')
        if len(slide.get('paragraphs', ())) > 1:
            found.append(f'{where}: keep at most one paragraph. Split distinct ideas across slides.')
        for steps in slide.get('flows', ()):
            if not steps or len(steps) > MAX_FLOW_STEPS or sorted(steps) != [str(i + 1) for i in range(len(steps))]:
                found.append(f'{where}: number the traced connectors in order from 1, up to {MAX_FLOW_STEPS} steps.')
    if not probe['title'] or probe['title'] == SAMPLE_TITLE:
        found.append(f"the <title> is {probe['title'] or 'empty'!r}. Give the tab a short name of its own.")
    if probe['samples']:
        found.append(f"{probe['samples']} sample element(s) from the template remain (data-sample). "
                     'Replace or delete them.')
    exits = probe.get('exits', {})
    found += dict.fromkeys(event_attribute_finding(*seen) for seen in exits.get('events', ()))
    found += script_findings(text for kind, text in exits.get('scripts', ()) if not DATA_TYPE.fullmatch(kind))
    found += [REFRESH] if exits.get('refresh') else []
    for url in probe['external']:
        found.append(f'references an external asset {url}. Inline it, or drop it.')
    for anchor in probe.get('duplicates', []):
        found.append(f'duplicate anchor {anchor!r}. Give each destination a unique id.')
    for link in probe.get('links', []):
        found.append(f'broken or unsupported link {link!r}. Use a named link to a valid fragment or HTTP(S) source.')
    if probe['contrast'] is not None and probe['contrast'] < MIN_ACCENT_CONTRAST:
        found.append(f"--accent {probe['accent']} gives white text a contrast of {probe['contrast']:.1f}:1; "
                     f'it needs {MIN_ACCENT_CONTRAST}:1, so that accent-coloured text stays readable too. Darken it.')
    if re.search(r'\d', probe['barText']):
        found.append(f"the top bar shows a number ({probe['barText']!r}). No slide counter.")
    if not probe['hasTheme']:
        found.append('no light/dark switch (a button with id "theme").')
    return found + diagram_document_findings(probe) + decision_findings(probe) + placeholder_findings(probe)


# An id that stands in for one nobody has raised yet: anything with a question mark in it (D?1, D?, ?), and the
# usual stand-ins. In running text only the D? form is looked for, because "TBD" is an ordinary word there. A bare
# "D?" counts only in the middle of a sentence, so a question that ends in "option D?" passes.
PLACEHOLDER_ID = re.compile(r'\?|^(?:d-?)?(?:tbd|tba|todo)(?:-?\d+)?$|^(?:d-?)?(?:x+|n+)$|^d$', re.I)
PLACEHOLDER_TEXT = re.compile(r'(?<![A-Za-z0-9])D\?(?:\d+|\?+|(?=[,;:).]|\s+[a-z]))(?![A-Za-z])')
ASK_FOR_IDS = 'Assign D1, D2 and so on in report order.'


def decision_findings(probe):
    found = []
    decisions = probe['decisions']
    if decisions and not re.fullmatch(r'(?=.{1,32}$)[a-z0-9]+(?:-[a-z0-9]+)*', probe['reportId']):
        found.append('give the report a short name such as library-hours (data-report-id on <main>).')
    for index, d in enumerate(decisions, 1):
        where = f"slide {d['slide']}: decision {d['id'] or 'with no id'}"
        if not d['id']:
            found.append(f'{where}: set data-id. {ASK_FOR_IDS}')
        elif PLACEHOLDER_ID.search(d['id']):
            found.append(f"{where}: the id is a placeholder. {ASK_FOR_IDS}")
        elif d['id'] != f'D{index}':
            found.append(f'{where}: expected D{index}. {ASK_FOR_IDS}')
        elif d['anchor'] != d['id']:
            found.append(f"{where}: give its section id=\"{d['id']}\", so the fragment opens at it.")
        if d['options'] > 26:
            found.append(f"{where}: the copy controls support up to 26 lettered options.")
        elif d['options'] < 2:
            found.append(f"{where}: a decision needs at least two options.")
        if d['recommended'] != 1:
            found.append(f"{where}: {d['recommended']} options are marked recommended. Mark exactly one.")
        if d['costed'] < d['options']:
            found.append(f'{where}: every option says what it costs (class "costs").')
        if d['copyable'] != d['options']:
            found.append(f'{where}: every option needs a visible native Copy answer button in the tab order.')
    return found


def placeholder_findings(probe):
    """A placeholder id written in the text of a slide: "see D?1", "D? is still open"."""
    found = []
    for slide in probe['slides']:
        said = sorted(set(PLACEHOLDER_TEXT.findall(slide.get('own', slide.get('text', '')))) - set(slide.get('ids', ())))  # its own id is reported once
        if said:
            found.append(f"slide {slide['n']}: the text names a placeholder decision id ({', '.join(said)}). "
                         f'{ASK_FOR_IDS}')
    return found


class Browser:
    def __init__(self, binary):
        self.binary = binary
        self.session = f'readout-check-{os.getpid()}-{secrets.token_hex(3)}'
        self.started = False
        # On every command, because agent-browser restarts the browser when its launch arguments change.
        # Last, because Chromium keeps the last value of a repeated switch. The reader's proxy switches are
        # left out. agent-browser 0.45.1 splits the variable at newlines and at commas before another switch;
        # 0.26.0 splits at every comma, so what stands before an argument's first comma is a switch there.
        own = [arg.strip() for arg in re.split(r'\n|,(?=\s*-)', os.environ.get('AGENT_BROWSER_ARGS', ''))]
        own = [arg for arg in own if arg and not OVERRIDES_NO_NETWORK.fullmatch(arg.split(',')[0].strip())]
        self.env = os.environ | {'AGENT_BROWSER_ARGS': '\n'.join([*own, *NO_NETWORK])}

    def run(self, *args, stdin=None):
        self.started = True
        try:
            done = subprocess.run([self.binary, '--session', self.session, *args], input=stdin,
                                  capture_output=True, text=True, timeout=90, env=self.env)
        except subprocess.TimeoutExpired:
            raise CheckError(f'agent-browser {args[0]} timed out') from None
        if done.returncode:
            raise CheckError(f'agent-browser {args[0]} failed: {(done.stderr or done.stdout).strip()[:300]}')
        return done.stdout

    def eval(self, script):
        try:
            reply = json.loads(self.run('eval', '--json', '--stdin', stdin=script))
        except json.JSONDecodeError:
            raise CheckError('agent-browser eval returned no JSON') from None
        if not reply.get('success'):
            raise CheckError(f"script failed in the page: {str(reply.get('error'))[:300]}")
        return reply['data']['result']

    def requested_assets(self, deck_url):
        reply = json.loads(self.run('network', 'requests', '--json'))
        if not reply.get('success'):
            raise CheckError('agent-browser could not report resource requests')
        return [request['url'] for request in reply['data']['requests']
                if request['url'] != deck_url and not request['url'].startswith(('data:', 'blob:'))]

    def close(self):
        if self.started:
            try:
                done = subprocess.run([self.binary, '--session', self.session, 'close'], capture_output=True, timeout=60,
                                      env=self.env)
                closed = done.returncode == 0
            except (OSError, subprocess.TimeoutExpired):
                closed = False
            if not closed:
                print(f'check-render: could not close browser session {self.session}; close it with '
                      f'`agent-browser --session {self.session} close`.', file=sys.stderr)


def shoot(browser, probe, height, out, stem):
    """One screenshot per slide; a slide taller than the window gets one per window-height."""
    for old in out.glob(f'{stem}-*.png'):  # an earlier run's shots would pass for this run's
        if SHOT_NAME.match(old.name):
            old.unlink()
    for slide in probe['slides']:
        offsets = list(range(0, max(slide['height'] - 8, 1), height))
        for part, offset in enumerate(offsets):
            top = min(slide['top'] + offset, max(slide['top'] + slide['height'] - height, slide['top']))
            browser.eval(f"window.scrollTo({{top: {top}, behavior: 'instant'}}); 1")
            suffix = '' if len(offsets) == 1 else 'abcdefghijklmnopqrstuvwxyz'[min(part, 25)]
            browser.run('screenshot', str(out / f"{stem}-{slide['n']:02d}{suffix}.png"))


def keys_findings(browser):
    """Each key must land exactly on the neighbouring slide's top.

    The keydown is dispatched in the page, not pressed: a real arrow key that no script handles
    made the browser drop the page under test, and a real PageDown would scroll by itself.
    """
    tops = browser.eval("[...document.querySelectorAll('.slide')].map(s => s.offsetTop)")
    if len(tops) < 2:
        return []
    found = []
    for key, start, target in (('ArrowRight', 0, 1), ('ArrowLeft', 1, 0), ('PageDown', 0, 1), ('PageUp', 1, 0)):
        browser.eval(f"window.scrollTo({{top: {tops[start]}, behavior: 'instant'}}); 1")
        for _ in range(8):  # a slide taller than the window is paged through first
            went = browser.eval(f"({{left: document.body.dispatchEvent(new KeyboardEvent('keydown', {{key: '{key}', "
                                "bubbles: true, cancelable: true})), y: Math.round(scrollY)})")
            if went['left']:  # not cancelled: nothing handles the key, or the browser would scroll as well
                found.append(f"{key} is not handled: it must move one slide and cancel the browser's own "
                             'scrolling (preventDefault).')
                break
            if abs(went['y'] - tops[target]) <= 2:
                break
        else:
            found.append(f'{key} does not move one slide.')
    return found


def focus_findings(browser, label):
    """Check entry reachability with native Tab input."""
    browser.eval(FOCUS_SETUP)
    browser.run('press', 'Tab')
    focus = browser.eval('window.__readoutFocus()')
    found = []
    if not focus['skip']:
        found.append(f'{label}: the first Tab did not reach the link that skips to the report.')
    for _ in range(8):
        if focus['theme']:
            return found
        browser.run('press', 'Tab')
        focus = browser.eval('window.__readoutFocus()')
    return found + [f'{label}: Tab did not reach the theme button near the report entry.']


def decision_copy_findings(browser, report_id, label, screenshot):
    """Copy an individual answer and a partial reply, then deny the clipboard."""
    browser.eval(r"""
        (() => {
          const button = document.querySelector('.decision > .option > button.copy-answer');
          button.focus();
          window.__readoutCopy = null;
          Object.defineProperty(navigator, 'clipboard', {configurable: true, value: {
            writeText(text) { window.__readoutCopy = text; return Promise.resolve(); }
          }});
          return true;
        })()
    """)
    expected = f'{report_id} D1: A'
    try:
        browser.run('press', 'Enter')
        if browser.eval('window.__readoutCopy') != expected:
            return [f'{label}: activating the first Copy answer button by keyboard did not copy {expected!r}.']
        chosen = browser.eval("""(() => {
            const radio = document.querySelector('.decision > .option input[type="radio"]');
            if (!radio) return false;
            radio.focus();
            return document.activeElement === radio && !radio.checked;
        })()""")
        if not chosen:
            return [f'{label}: the first option needs a focusable, initially unselected radio.']
        browser.run('press', 'Space')
        browser.eval('document.getElementById("reply-toggle")?.focus(); true')
        browser.run('press', 'Space')
        if not browser.eval('!!document.querySelector("#reply:popover-open")'):
            return [f'{label}: the Reply button did not open the reply by keyboard.']
        focused = browser.eval("""(() => {
            const copy = document.querySelector('.copy-reply');
            if (!copy) return false;
            window.__readoutCopy = null;
            copy.focus();
            return document.activeElement === copy;
        })()""")
        if not focused:
            return [f'{label}: choosing the first option by keyboard did not enable Copy reply.']
        browser.run('press', 'Enter')
        if browser.eval('[document.getElementById("reply-text")?.value, window.__readoutCopy]') != [expected, expected]:
            return [f'{label}: the visible reply and copied text should both read {expected!r}.']
        browser.eval(r"""
            Object.defineProperty(navigator, 'clipboard', {configurable: true, value: {
              writeText() { return Promise.reject(new Error('Clipboard denied')); }
            }}); true
        """)
        browser.run('press', 'Space')
        result = browser.eval(r"""
            (() => {
              const field = document.activeElement;
              const rect = field.getBoundingClientRect();
              return {
                selected: field.matches('textarea.copy-value[readonly]:not([hidden])')
                  && field.value.slice(field.selectionStart, field.selectionEnd),
                fits: rect.left >= 0 && rect.right <= document.documentElement.clientWidth + 1
                  && rect.width > 0 && rect.top >= 0 && rect.bottom <= innerHeight + 1,
              };
            })()
        """)
        if result['selected'] != expected or not result['fits']:
            return [f'{label}: denied clipboard did not select the reply {expected!r} in the viewport.']
        if screenshot:
            browser.run('screenshot', str(screenshot))
        browser.run('press', 'Escape')
        if not browser.eval('!document.querySelector("#reply:popover-open") && document.activeElement.id === "reply-toggle"'):
            return [f'{label}: Escape did not close the reply and return focus to its button.']
        return []
    finally:
        browser.eval('delete navigator.clipboard')


def check(path, out, lint_copy=True, strict_copy=False, screenshots=True, binary=None):
    """Returns (findings, notes). Raises CheckError if the check could not run."""
    binary = binary or shutil.which('agent-browser')
    if not binary:
        raise CheckError('agent-browser is not installed, so nothing was rendered. Install it '
                         '(npm i -g agent-browser && agent-browser install; tested with 0.26.0 and 0.45.1) '
                         'or check the render another way.')
    findings = standalone_findings(path)
    # Only a report without the MIT notice is worth opening: the others lack the policy, or could leave the page.
    if any('MIT notice' not in finding for finding in findings):
        return findings, []
    url = Path(path).resolve().as_uri()
    notes, browser, first = [], Browser(binary), True
    try:
        # A page must exist before the size is set: a browser started by `set` loses the first `open`.
        browser.run('open', 'about:blank')
        for width, height, ratio in SIZES:
            for scheme in SCHEMES:
                label = f'{width} px {scheme}'
                browser.run('set', 'viewport', str(width), str(height), str(ratio))
                # Reduced motion: no drifting shapes and no smooth scrolling, so shots are stable.
                browser.run('set', 'media', scheme, 'reduced-motion')
                browser.run('open', 'about:blank')  # start each run at the first sequential focus stop
                browser.run('network', 'requests', '--clear')
                browser.run('open', url)
                probe = browser.eval(PROBE)
                probe['external'] = sorted(set(probe['external']) | set(browser.requested_assets(url)))
                if probe['marked']:  # out and back again, an iframe is empty and a scrolled box is at its top
                    browser.run('open', 'about:blank')
                    browser.run('open', url)
                findings += focus_findings(browser, label)
                if first:
                    first = False
                    findings += document_findings(probe)
                    if not probe['slides']:
                        return findings, notes
                    notes += tall_slides(probe) + deck_notes(probe)
                    if lint_copy:
                        target = findings if strict_copy else notes
                        target.extend(f'Copy: {item}' for item in copy_findings(probe['slides']))
                    if probe['hasTheme']:
                        theme = browser.eval(THEME_PROBE)
                        if not (theme['switches'] and theme['returns']):
                            findings.append('the light/dark switch does not change the page and change it back.')
                    findings += keys_findings(browser)
                else:
                    for item in document_findings(probe):
                        if item not in findings:
                            findings.append(item)
                findings += render_findings(probe, label, desktop=width == SIZES[0][0])
                if screenshots:
                    out.mkdir(parents=True, exist_ok=True)
                    shoot(browser, probe, height, out, f'{width}-{scheme}')
                if (scheme == SCHEMES[0] and probe['decisions']
                        and not decision_findings(probe)):
                    screenshot = out / f'{width}-{scheme}-copy-fallback.png' if screenshots else None
                    findings += decision_copy_findings(browser, probe['reportId'], label, screenshot)
    finally:
        browser.close()
    return findings, notes


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('file', help='the readout HTML file')
    parser.add_argument('--out', help='folder for the screenshots (default: a new temporary folder)')
    copy_mode = parser.add_mutually_exclusive_group()
    copy_mode.add_argument('--no-copy', action='store_true', help='skip wording patterns and word limits')
    copy_mode.add_argument('--strict-copy', action='store_true', help='fail on wording patterns and word limits')
    parser.add_argument('--no-screenshots', action='store_true',
                        help='check only, for a quick second run after a fix')
    args = parser.parse_args(argv)
    path = Path(args.file).expanduser()
    if not path.is_file():
        print(f'check-render: no such file: {path}', file=sys.stderr)
        return 2
    shots = not args.no_screenshots
    out = None
    if shots:
        out = Path(args.out).expanduser() if args.out else Path(tempfile.mkdtemp(prefix='readout-check-'))
    try:
        findings, notes = check(path, out, lint_copy=not args.no_copy, strict_copy=args.strict_copy, screenshots=shots)
    except CheckError as error:
        print(f'check-render: could not run: {error}', file=sys.stderr)
        return 2
    except Exception as error:  # a crash is not a finding: exit 1 is reserved for the readout's faults
        print(f'check-render: could not run: {type(error).__name__}: {error}', file=sys.stderr)
        return 2
    if shots:
        print(f'Screenshots: {out}')
    for note in notes:
        print(f'NOTE: {note}')
    if findings:
        print(f'FAIL: {len(findings)} finding(s)')
        for finding in findings:
            print(f'  - {finding}')
        return 1
    print('PASS at 1280 and 375 px, light and dark.' + (' Now look at the screenshots.' if shots else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main())

"""Checks for check-render.py: the wording patterns without a browser, the render with one.

Run: python3 -B tests/test_check_render.py
The render tests are skipped when the agent-browser CLI is not installed.
"""
import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / 'skills' / 'readout'
SCRIPT = SKILL / 'scripts' / 'check-render.py'
TEMPLATE = SKILL / 'assets' / 'template.html'
spec = importlib.util.spec_from_file_location('check_render', SCRIPT)
check_render = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_render)


def clean_template():
    """The template as an agent should leave it: no sample markers, a title of its own."""
    html = TEMPLATE.read_text().replace(' data-sample>', '>')
    return html.replace(f'<title>{check_render.SAMPLE_TITLE}</title>', '<title>Library Returns</title>')


def slide(headline, text='', n=2, decision=False, sources=False):
    return {'n': n, 'headlines': [headline] if headline else [], 'text': f'{headline}\n{text}',
            'decision': decision, 'sources': sources}


def decision(**changes):
    return {'slide': 4, 'id': 'D1', 'anchor': 'D1', 'options': 2, 'recommended': 1,
            'costed': 2, 'copyable': 2} | changes


def probe(**changes):
    base = {'width': 375, 'window': 800, 'scrolls': False, 'scrollWidth': 375, 'wide': [],
            'cut': [], 'chartText': [], 'samples': 0,
            'external': [], 'accent': '#3b2bff', 'contrast': 7.06, 'barText': 'Light / dark', 'hasTheme': True,
            'reportId': 'library-hours', 'decisions': [], 'title': 'Hosting Readout',
            'slides': [slide('Reusing the docs set-up costs about $0 to 4 a month', n=1)]}
    return dict(base, **changes)


class CopyTests(unittest.TestCase):
    def findings(self, *slides):
        return check_render.copy_findings(list(slides))

    def test_statement_headlines_and_plain_text_pass(self):
        self.assertEqual(self.findings(
            slide('Reusing the docs set-up costs about $0 to 4 a month', 'For the team. Prices from vendor pages.', n=1),
            slide('Installing dependencies takes more than half of every run', '26 min. The job ends in one minute.'),
            slide('The overview page loads in 9 seconds', "It fails in today's build."),
            slide('The download and the tests take 40 of the 48 minutes'),
            slide('Neither of the free options costs anything to run'),
            slide('Should the cache be shared with forks?', 'Recommend: no', decision=True),
            slide('Sources', 'Vendor pricing page, read today.', sources=True)), [])

    def test_summary_and_label_headlines_fail(self):
        for headline in ('In one minute', 'TL;DR', 'At a glance', 'Key takeaways', 'Summary', 'Overview',
                         'Hosting options', 'What was built', 'Next steps', 'Thank you', 'Questions?',
                         'The takeaway for the team', 'A recap of the work so far', 'Overview of the three options',
                         'The work so far: a summary', 'Six things I could not verify',
                         'Three ways to a faster build'):
            with self.subTest(headline=headline):
                self.assertTrue(self.findings(slide(headline)), headline)

    def test_five_words_is_the_shortest_statement(self):
        for headline in ('Caching wins', 'Caching wins outright', 'The cache is cold'):
            found = self.findings(slide(headline))
            self.assertEqual(len(found), 1, found)
        self.assertIn('too short to say what you found', self.findings(slide('The cache is cold'))[0])
        self.assertEqual(self.findings(slide('The cache is always cold')), [])
        self.assertEqual(self.findings(slide('Sources', sources=True)), [])

    def test_a_headline_that_leads_with_a_count_fails(self):
        for headline in ('Five rules now lag the repo they describe', 'Four steps account for 43 of the 48 minutes',
                         'Two options cost nothing to run', 'Twenty-six rules now lag the repo they describe',
                         'Three services lose hours of logs every night',
                         'The three options differ mostly in upkeep', 'All 46 tests pass on the new branch',
                         'Several rules in the main guide are out of date', 'A handful of files still name the old tool',
                         'Only two builds finished before the cache filled', '"Seven places still call the old API"'):
            with self.subTest(headline=headline):
                found = self.findings(slide(headline))
                self.assertEqual(len(found), 1, found)
                self.assertIn('leads with a count', found[0])

    def test_a_headline_that_leads_with_a_measure_passes(self):
        for headline in ('26 of the 48 minutes go on downloading packages', '48-minute builds are now the norm on main',
                         '2026 is the first year the build ran every night', '23 Nov is when the old tool was retired',
                         '$90 a month buys a build that is still 12 minutes slower', '90% of builds download the same packages',
                         'Two minutes of every build go on checking code style', 'Three days of work would move us off the old runner',
                         '3D views load slowly on the first visit', 'One build in five fails on the first try',
                         'The main guide still tells agents to use a tool we retired on 23 Nov',
                         'Only the download and the tests are worth changing',
                         '3 of 4 builds hit the stale copy of the packages', 'Two thirds of build time goes on downloading packages',
                         'Two in five builds fail on the first try', '500 errors spike when the cache restarts',
                         '404 pages now redirect to the search page', '2024 tests ran slower than the 2023 ones did',
                         'Since 2025 the checks have run on every push', 'Postgres 16 fixes the lock bug we hit in May'):
            with self.subTest(headline=headline):
                self.assertEqual(self.findings(slide(headline)), [])

    def test_a_headline_that_counts_work_items_fails(self):
        for headline in ('The audit found five stale rules in the main guide', 'The review closed with 12 findings and no blockers',
                         'The branch passes its 46 unit tests after the change',
                         'The plugin took thirteen changes in the last week of November',
                         '3 of the 5 checks fail on a clean machine', 'The team fixed 120 errors in the first week',
                         'The review found 3 bugs the tests had missed', 'Codex found 5 issues that block the release',
                         'The change touched code in 12 files across the plugin', 'The fix was read by 3 reviewers before it merged'):
            with self.subTest(headline=headline):
                found = self.findings(slide(headline))
                self.assertEqual(len(found), 1, found)
                self.assertIn('counts work items', found[0])
        for headline in ('Make the two changes one at a time, saved packages first',
                         'The build is 12 minutes slower than with the two free changes',
                         'The fix for the slow build ticket runs in every pull request',
                         'The new runner on Node 20 runs the tests twice as fast', 'The upgrade to Python 3 changes the default encoding',
                         'The login fails because step 2 checks the token too early', 'The cache was empty when the 3 Dec runs failed',
                         'The build broke because PR 1234 changes the schema', 'The phone asks again because iOS 17 issues a new prompt'):
            with self.subTest(headline=headline):
                self.assertEqual(self.findings(slide(headline)), [])

    def test_a_headline_built_on_a_contrast_fails(self):
        for headline in ('The build needs a cache, not bigger machines', 'This is a caching problem — not a hardware one',
                         'The slow step is not just the download but the tests too',
                         "The cache isn't broken, it's never filled on a clean machine",
                         'Fewer downloads on every build, more time for the tests',
                         'The outage was not a bug but a missing setting'):
            with self.subTest(headline=headline):
                found = self.findings(slide(headline))
                self.assertTrue(any('built on a contrast' in f for f in found), found)

    def test_a_plain_headline_with_not_in_it_passes(self):
        for headline in ('The saved copy is not reused when the package list changes',
                         'The fix is merged, not yet deployed to the build machines',
                         'Bigger machines do nothing about the repeated download',
                         'Reuse a copy only on an exact match rather than a near one'):
            with self.subTest(headline=headline):
                self.assertEqual(self.findings(slide(headline)), [])

    def test_a_slogan_headline_fails(self):
        cases = {'The rules live in one file. Every agent reads it.': 'more than one sentence',
                 'Reuse the docs set-up: about $0 to 4 a month': 'punchline',
                 'The cache is cold — and nobody noticed for a month': 'punchline',
                 'The build is finally fast again!': 'exclamation',
                 'The build has one more problem…': 'ellipsis',
                 'Saved Packages Make Every Build Faster': 'Title Case'}
        for headline, why in cases.items():
            with self.subTest(headline=headline):
                found = self.findings(slide(headline))
                self.assertEqual(len(found), 1, found)
                self.assertIn(why, found[0])
        for headline in ('The build at 10:30 failed because the cache was cold',
                         'Version 1.2 of the runner fixes the cache key', 'The GitHub Actions cache fills up by Friday'):
            with self.subTest(headline=headline):
                self.assertEqual(self.findings(slide(headline)), [])
        own = dict(slide('D41: Should forks reuse the saved packages?', decision=True), ids=['D41'])
        self.assertEqual(check_render.headline_findings(own), [])

    def test_question_headline_needs_a_decision_card(self):
        self.assertTrue(self.findings(slide('So what does this mean for the team?')))
        self.assertEqual(self.findings(slide('So what does this mean for the team?', decision=True)), [])

    def test_slide_without_a_headline_fails(self):
        self.assertTrue(self.findings(slide('', 'Some text with no headline.')))

    def test_counts_about_the_readout_fail(self):
        for text in ('8 calls are yours. Each has a recommendation.', 'This deck has 15 slides.',
                     'Three questions for you at the end.', 'Researched over two hours.', 'Decision 2 of 8.',
                     'Two of its changes need your approval.', 'Three decisions await your answer.',
                     'Two ops-hub changes need your approval.',
                     'After six hours of research, one option stood out.'):
            with self.subTest(text=text):
                self.assertTrue(self.findings(slide('Caching removes 22 of the 26 minutes', text)), text)

    def test_counts_about_the_subject_pass(self):
        for text in ('The suite has 8 calls to the pricing API.', 'Slide 15 of the vendor deck gives the price.',
                     'The form asks the customer three questions.', '43 criteria in eight categories.',
                     'Removing the command needs your approval.', 'All 3 teams need your team to finish first.',
                     'The build waits for you to merge the fix.', 'Two runners wait on the queue each night.',
                     'In 2026 the release waits for you.', 'Version 2 waits for your approval.', 'PR #12 needs your review.',
                     'The 3 jobs that wait for your build to finish.',
                     'The job runs for 20 minutes and then waits for your approval.',
                     'After 2 failed attempts the installer waits for you to retry.', 'Step 3 of the wizard waits for your input.',
                     'Since version 2 the CLI waits for your confirmation before it deletes anything.',
                     'Port 8080 is waiting for your connection.', 'The 3 jobs that wait for your build run at night.',
                     'A few minutes wait for you at the gate.', 'The job runs for 20 minutes and then needs your approval.',
                     'Since 2024 all releases need your sign-off.', 'From 1 December all releases need your sign-off.',
                     'Since 26 November fork builds wait for your approval.', 'On 3 Dec fork builds wait for your approval.',
                     'From 3 December the releases wait for your approval before they ship.',
                     'At 2 am both jobs wait for your approval.'):
            with self.subTest(text=text):
                self.assertEqual(self.findings(slide('Caching removes 22 of the 26 minutes', text)), [], text)

    def test_plain_sentences_near_the_filler_patterns_pass(self):
        for text in ('Packages are in short supply on the mirror.', 'The catch block swallows the error.',
                     'Tests run in short-lived containers.', 'The job polls in short intervals.',
                     'A catch-all handler swallows the error.', 'One trap door on the rack stays shut.',
                     'The cache is not shared; this is why builds repeat the download.',
                     'The cache is not shared, it is why builds are slow.', 'Keep the p99 below 200ms on every run.',
                     'Alerts fire with the CPU above 80% for a minute.',
                     'The cache is not shared. It is rebuilt on every run.', 'The cache is not filled, so the build is slow.',
                     'The build does not use the cache.', 'The news of the outage reached the team late.'):
            with self.subTest(text=text):
                self.assertEqual(self.findings(slide('Caching removes 22 of the 26 minutes', text)), [], text)

    def test_filler_and_hype_fail(self):
        for text in ("Let's dive in.", 'Here’s the thing: the cache is cold.', "It's worth noting that CI is slow.",
                     'A seamless upgrade.', 'This is a game-changer.', 'In a nutshell, cache it.',
                     'The bottom line: cache it.', 'A deep dive into the build.', 'We delve into the cache.',
                     'The team can leverage the cache.', 'It utilises a shared cache.', 'The real story is the cache.',
                     'The catch is the cold cache.', 'The good news is that it is free.', 'Simply put, cache it.',
                     'In short, cache it.', 'It is not just a cache but a shared one.',
                     'Two settings on this Mac also wait for you.', 'Three choices are waiting on you.',
                     'Two of them still wait for your answer.', 'Two approvals wait for you.',
                     'The three pull requests that wait for your review are in the table.',
                     'Three questions wait for your reply.', 'Two questions are waiting for your response.',
                     "The cache isn't slow, it's empty.", "The cache isn't the problem; that's the lock.",
                     'The reviewer noticed one trap: a job without a branch counts as a build.',
                     'There is a catch: the copy goes stale.',
                     "It isn't the cache, it's how the lock is taken.", 'A holistic view of the build.', 'The key insight is the cache.'):
            with self.subTest(text=text):
                self.assertTrue(self.findings(slide('Caching removes 22 of the 26 minutes', text)), text)


def plain(*blocks, cards=(), ids=(), n=2):
    """A slide given as its text blocks: a str is a paragraph, ('h', text) a headline, ('cell', text) a later cell."""
    made = []
    for b in blocks:
        kind, text = b if isinstance(b, tuple) else ('p', b)
        made.append({'text': text, 'head': kind == 'h', 'lead': kind != 'cell'})
    return dict(slide('Reuse saved packages to cut the build', n=n), blocks=made,
                cards=[{'what': '<div.opt> "card"', 'text': c} for c in cards], ids=list(ids))


class PlainWordsTests(unittest.TestCase):
    def findings(self, *blocks, **kw):
        return check_render.plain_findings(plain(*blocks, **kw))

    def test_codes_before_their_meaning_fail(self):
        for block in (('h', 'R-1 blocks the release'), ('h', 'S7 needs B2 first'), 'OPS-123: the login times out.',
                      'D41 stays open.', 'M1 slips a week.', '(R-12) The form loses the order.',
                      'The form is fine.\nB2 drops the order.', 'S7a ships later.',
                      '“R-1” blocks the release.', '[S7] ships late.', '• B2 drops the order.',
                      'CVE-2024-3094 lets a stranger in.', ('h', 'The release waits\nR-1 blocks it')):
            with self.subTest(block=block):
                found = self.findings(block)
                self.assertEqual(len(found), 1, found)
                self.assertIn('starts with the code', found[0])
                self.assertIn('slide 2', found[0])

    def test_codes_after_their_meaning_and_everyday_tokens_pass(self):
        for block in (('h', 'The login times out after a minute'), 'The slow-build ticket CI-204 is closed.',
                      'Q3 sales fell.', 'UTF-8 names break the export.', 'H1 hiring is on plan.', '3D views load slowly.',
                      'B2B orders take a day.', 'A form loses the order.', 'I ran it twice.', 'SHA-256 hashes match.',
                      ('cell', 'OPS-123'), 'COVID-19 closed the office.', '26 min', 'P95 latency doubled.',
                      'P1 incidents fell to zero.', 'FY25 revenue is flat.', 'GPT-5 answers faster.',
                      'GPT-4o costs less.', 'EC2 machines cost more.', 'ES2022 syntax breaks the build.',
                      'W12 is the busiest week.', 'HTTP2 halves the requests.', 'SOC2 audits take a month.',
                      'AES-256 encrypts the backups.', 'S3 holds the files.', 'H100 machines cost more.'):
            with self.subTest(block=block):
                self.assertEqual(self.findings(block), [])

    def test_a_decisions_own_id_is_fine(self):
        self.assertEqual(self.findings(('h', 'D41: Should forks reuse the saved packages?'), ids=['D41']), [])
        self.assertTrue(self.findings(('h', 'D40: Should forks reuse the saved packages?'), ids=['D41']))

    def test_long_sentences_fail_and_short_ones_pass(self):
        longest = ' '.join(['word'] * 34) + ' end.'
        self.assertEqual(self.findings(longest + ' ' + longest), [])
        found = self.findings('Short one. ' + ' '.join(['word'] * 35) + ' end. Short again.')
        self.assertEqual(len(found), 1)
        self.assertIn('a sentence of 36 words', found[0])
        # A middle dot and a line break end a sentence; punctuation alone is not a word.
        self.assertEqual(self.findings(' · '.join([' '.join(['w'] * 20)] * 3)), [])
        self.assertEqual(self.findings('\n'.join([' '.join(['w'] * 20)] * 3)), [])
        self.assertEqual(self.findings(' '.join(['w'] * 35) + ' — – · ...'), [])

    def test_sources_slide_may_run_long(self):
        long = ' '.join(['ci/branch-a at 4f1c2aa,'] * 12)
        self.assertEqual(check_render.plain_findings(dict(plain(long), sources=True)), [])
        self.assertTrue(check_render.plain_findings(dict(plain('OPS-123. The ticket.'), sources=True)))

    def test_crowded_cards_fail(self):
        self.assertEqual(self.findings(cards=['A card. ' * 30]), [])
        found = self.findings(cards=['A card. ' * 30 + 'more'])
        self.assertEqual(len(found), 1)
        self.assertIn('a card of 61 words', found[0])

    def test_plain_findings_are_part_of_the_copy_check(self):
        self.assertTrue(check_render.copy_findings([plain(('h', 'R-1 blocks the release'))]))


def column(head, *cells, q=False):
    return {'head': head, 'cells': [{'text': c, 'q': q} for c in cells]}


def tabled(*columns, prose=(), sources=False, cards=True):
    """A slide with one table of these columns (or none), some prose, and cards unless cards=False."""
    return dict(slide('Reuse saved packages to cut the build'), tables=[list(columns)] if columns else [],
                prose=list(prose), sources=sources, cards=[{'what': '<div.opt>', 'text': 'A card.'}] if cards else [])


class FillerTests(unittest.TestCase):
    def test_a_column_of_quoted_fragments_fails(self):
        quotes = column('In its words', '“with no mode to choose”', '"you can\'t switch back"',
                        '‘generally available’ (changelog)')
        found = check_render.filler_findings(tabled(column('When', 'March', 'June', 'July'), quotes))
        self.assertEqual(len(found), 1, found)
        self.assertIn('"In its words" is mostly short quotes (3 of 3', found[0])
        self.assertIn('slide 2', found[0])
        for head in ('Quote', 'Source', 'Notes', 'Verbatim', 'In their words', 'Evidence'):
            with self.subTest(head=head):
                self.assertTrue(check_render.filler_findings(tabled(column(head, '"a"', '"b"'))))
        self.assertTrue(check_render.filler_findings(tabled(column('Quoted', 'no mode to choose',
                                                                   'you cannot switch back', q=True))))

    def test_columns_that_say_the_thing_pass(self):
        for col in (column('What changed', 'One build mode for everyone', 'Old builds cannot be switched back',
                           'Open to every account'),
                    column('In its words', '“with no mode to choose”', 'Old builds cannot be switched back',
                           'Open to every account'),  # one quote in three is not mostly
                    column('Said', '“A single quote alone”'),  # one cell is not a column of them
                    column('Quote', '“The service is retired on 1 March and every build after that date fails '
                           'unless it moves to the new runner first,” the notice says.',
                           '“Every account moves to the new plan in June whatever it chose before, and the old '
                           'plan’s price is not kept,” it adds.'),  # full sentences, not fragments
                    column('Today', '26 min', '14 min'),
                    # Quotes whose words are the subject, under a heading that does not say evidence.
                    column('Error message', '"Permission denied"', '"Disk full"', '"Timeout after 30 s"'),
                    column('Pull request', '"Fix flaky login test" (#412)', '"Cache the packages" (#413)'),
                    column('Plan', '"Starter" plan', '"Team" plan', '"Enterprise" plan'),
                    column('Flag', "'strict'", "'loose'", "'off'"),
                    column('', '“cold cache”', '“warm cache”'),
                    column('Data source', '"orders.csv"', '"refunds.csv"'),
                    column('Release notes', '"Fix flaky login test"', '"Cache the packages"'),
                    column('Source string', '"Save"', '"Cancel"'),
                    column('Proposed wording', '"Save draft"', '"Discard"'),
                    column('What it says', '"Permission denied"', '"Disk full"')):
            with self.subTest(column=col['head']):
                self.assertEqual(check_render.filler_findings(tabled(col)), [])

    def test_the_sources_slide_may_quote(self):
        for text in ('If the merge slips, the release date slides by a week.',
                     'The price slides whenever the exchange rate moves.', 'The window slides open when the sensor trips.',
                     'The onboarding carousel resets to the first slide when the phone rotates.',
                     'Each slide in the carousel loads its image only when it comes into view.',
                     'The slide deck you sent the board quotes the old price.',
                     'The first two slides of the investor deck still show last year\'s numbers.',
                     'Check the slide deck before the board meeting.', 'Read the slide notes first.'):
            with self.subTest(text=text):
                self.assertEqual(check_render.filler_findings(tabled(prose=[text])), [])
        quotes = column('Supports', '“generally available”', '“you can\'t switch back”')
        self.assertEqual(check_render.filler_findings(tabled(quotes, sources=True)), [])

    def test_text_that_points_at_the_layout_fails(self):
        for text in ('The second row is the change in the machinery: builds now share one runner.',
                     'The left card shows the cheaper option.', 'As above, the cache is cold.', 'The follow-ups are the lanes, the lock above and a real run.',
                     'The table above lists every step.', 'The card on the right is the cheaper one.',
                     'See the previous slide for the prices.', 'Read the Codex slide first.', 'As shown on the cost slide, the price doubles.', 'Go back to that slide for the prices.', 'The third column is where it came from.',
                     'The bottom row is the one to watch.', 'Both numbers are shown below.',
                     'The card on the left shows the cheaper option.'):
            with self.subTest(text=text):
                found = check_render.filler_findings(tabled(column('Step', 'Download'), prose=[text]))
                self.assertEqual(len(found), 1, found)
                self.assertIn('points at the layout', found[0])

    def test_text_that_says_the_thing_passes(self):
        for text in ('Builds now share one runner, so a slow build holds up the others.',
                     'Lower left is better. Hollow points cost money every month.',
                     'Each grid line is ten times the one below.', 'The floor above ours has the servers.', 'Builds over the limit above 40 minutes fail.',
                     'Keep the p99 below 200ms on every run.', 'Alerts fire with the CPU above 80% for a minute.',
                     'Runs with the cost above $5 are stopped.', 'Latency stays below 2 seconds.',
                     'The first build after a change takes 26 minutes.', 'Prices are above $4 a month.',
                     'The right fix is a shorter cache key.', 'The top three steps take 43 minutes.',
                     'The next release moves the button to the left.', 'The form has a second column of totals.',
                     # Layout words that name the subject, and numbers above or below a line.
                     'The left panel scrolls sideways on phones.', 'The first card on the dashboard loads in 4 seconds.',
                     'The second column of the CSV holds the email.', 'Errors seen below 1% after the fix.',
                     'Discounts given above 100 seats.', 'Costs given above average.',
                     'Drop the rows below the cutoff before the merge.', 'Keep the cards above the fold.'):
            with self.subTest(text=text):
                self.assertEqual(check_render.filler_findings(tabled(column('Step', 'Download'), prose=[text])), [])

    def test_a_layout_word_counts_only_for_a_part_the_slide_has(self):
        # On a slide with no table and no cards, rows, columns and panels are the subject, not the slide.
        for text in ('The last row is dropped by the parser.', 'The first column is the primary key.',
                     'The left panel is clipped on Safari.', 'The top card has a 2px gap on mobile.'):
            with self.subTest(text=text):
                self.assertEqual(check_render.filler_findings(tabled(prose=[text], cards=False)), [])
        self.assertTrue(check_render.filler_findings(tabled(column('Step', 'Download'), prose=[
            'The second row is the change.'], cards=False)))
        self.assertTrue(check_render.filler_findings(tabled(prose=['The left card shows the cheaper one.'])))
        # The rows component counts as cards.
        self.assertTrue(check_render.filler_findings(tabled(prose=['The second row is the one to watch.'])))

    def test_filler_findings_are_part_of_the_copy_check(self):
        self.assertTrue(check_render.copy_findings([tabled(prose=['As above, the cache is cold.'])]))


EXPLAINED = ('Every build starts on a clean machine, so it fetches every package before it can do anything else.')


def explained(*prose, text=None, **flags):
    """A slide given as its prose blocks. flags: figure, decision, sources, answer."""
    return dict(slide('The build downloads every package again each time', text if text is not None else ' '.join(prose)),
                prose=list(prose), **flags)


class ExplainingTests(unittest.TestCase):
    def findings(self, *prose, **kw):
        return check_render.explaining_findings(explained(*prose, **kw))

    def test_a_slide_that_explains_its_point_passes(self):
        self.assertEqual(self.findings(EXPLAINED), [])
        self.assertEqual(self.findings(EXPLAINED, 'It takes 26 minutes.'), [])

    def test_a_slide_of_fragments_fails(self):
        for prose in ((), ('26 minutes, every build.',), ('Downloads every package.', 'Runs the tests one by one.')):
            with self.subTest(prose=prose):
                found = self.findings(*prose)
                self.assertEqual(len(found), 1, found)
                self.assertIn('nothing here explains the headline', found[0])
        # Twelve words is enough; the answer, a decision and the sources need no explanation of their own.
        self.assertEqual(self.findings('The build fetches every package from the internet before it runs any test.'), [])
        self.assertTrue(self.findings('The build fetches every package from the internet before any test.'))
        for flag in ('decision', 'answer', 'sources'):
            self.assertEqual(self.findings('Short.', **{flag: True}), [], flag)

    def test_a_pile_of_tallies_fails(self):
        self.assertTrue(self.findings(EXPLAINED, 'Thirteen changes merged. 46 tests pass and 9 findings were accepted.'))
        found = self.findings(EXPLAINED, 'All 46 tests pass. I changed 12 files over three rounds of review.')
        self.assertEqual(len(found), 1, found)
        self.assertIn('counts work items 3 times (46 tests, 12 files, three rounds)', found[0])
        for prose in ('The suite has 3,180 tests and runs them one after another.',
                      'Two of 3,180 tests fail, and both touch the same 4 files.',  # two counts are not a pile
                      'The two changes passed the 46 tests in those three rounds, across 12 files.',  # named, not counted
                      'After 26 minutes of tests and 3 days of fixes the build was green.',  # measures
                      'PR #64 fixes the restart, version 2 rules out the old path and D41 changes nothing.'):
            with self.subTest(prose=prose):
                self.assertEqual(self.findings(EXPLAINED, prose), [])

    def test_a_page_of_prose_fails(self):
        para = ' '.join(['The build fetches every package again because nothing is kept between one run and the next.'] * 5)
        self.assertEqual(len(words := para.split()), 80)
        self.assertEqual(self.findings(para), [])
        self.assertEqual(self.findings(para, figure=True), [])
        beside = self.findings(para, EXPLAINED, figure=True)  # 98 words beside a drawing
        self.assertEqual(len(beside), 1, beside)
        self.assertIn('98 words of text beside a diagram or chart', beside[0])
        self.assertEqual(self.findings(para, EXPLAINED), [])  # the same text with no drawing is under the limit
        full = self.findings(para, para)
        self.assertEqual(len(full), 1, full)
        self.assertIn('160 words of text (the limit is 150)', full[0])
        self.assertEqual(self.findings(para, para, decision=True), [])  # options and their costs take room
        # Words in table cells count like any other text, so moving sentences into a table does not hide them.
        self.assertEqual(self.findings(para, tableWords=70), [])
        tabled_up = self.findings(para, tableWords=71)
        self.assertEqual(len(tabled_up), 1, tabled_up)
        self.assertIn('151 words of text (the limit is 150)', tabled_up[0])
        self.assertIn('91 words of text beside a diagram', self.findings(para, tableWords=11, figure=True)[0])
        self.assertEqual(self.findings(para, para, figure=True, decision=True), [])

    def test_clipped_sentences_run_together_fail(self):
        for prose in ('The cache is cold on every build. Simple. Fast. Free.', 'The slide is cut. Gone. Done.'):
            with self.subTest(prose=prose):
                found = self.findings(EXPLAINED, prose)
                self.assertEqual(len(found), 1, found)
                self.assertIn('clipped sentences', found[0])
        self.assertEqual(self.findings(EXPLAINED, 'It takes 26 minutes. The tests take 14 more.'), [])
        self.assertEqual(self.findings(EXPLAINED, 'I ran it twice. It passed.'), [])  # one short sentence is fine
        # A line of items set apart by middle dots is a list of who, when and what, not sentences.
        self.assertEqual(self.findings(EXPLAINED, 'For the platform team · 3 Dec · CI-204 · main branch'), [])
        self.assertTrue(self.findings(EXPLAINED, 'Fixed it. Done. Shipped. · Taylor'))

    def test_a_rhetorical_question_fails_outside_a_decision(self):
        found = self.findings(EXPLAINED, 'So why is the build slow? It downloads everything.')
        self.assertEqual(len(found), 1, found)
        self.assertIn('a question the reader cannot answer', found[0])
        self.assertEqual(self.findings(EXPLAINED, 'So why is the build slow?', decision=True), [])
        self.assertEqual(self.findings(EXPLAINED, 'The prompt asks “Overwrite the saved copy?” on every run.'), [])

    def test_a_flow_left_in_words_fails_without_a_diagram(self):
        chain = ('The build fetches the code, then downloads every package, then runs the tests one after another '
                 'on one machine.')
        arrows = 'fetch -> download -> test'
        for prose, text in ((chain, None), (EXPLAINED, EXPLAINED + ' ' + arrows), (EXPLAINED, 'A → B → C')):
            with self.subTest(prose=prose, text=text):
                found = self.findings(prose, text=text)
                self.assertEqual(len(found), 1, found)
                self.assertIn('describes a flow in words', found[0])
                self.assertEqual(self.findings(prose, text=text, figure=True), [])
                self.assertEqual(self.findings(prose, text=text, decision=True), [])
        for prose in ('The next clean build then breaks for no visible reason.',
                      'Someone splits the tests again now and then, and the build then stays fast.',
                      'The cache key maps a branch -> a folder.'):
            with self.subTest(prose=prose):
                self.assertEqual(self.findings(EXPLAINED, prose), [])

    def test_explaining_findings_are_part_of_the_copy_check(self):
        self.assertTrue(check_render.copy_findings([explained('Short.')]))
        self.assertEqual(check_render.copy_findings([explained(EXPLAINED)]), [])


def diagram(**changes):
    return dict({'slide': 3, 'smallest': 11.8, 'small': [], 'outside': [], 'overlaps': [], 'spills': [],
                 'named': True, 'boxes': 4, 'slanted': 0}, **changes)


class DiagramTests(unittest.TestCase):
    def test_a_sound_diagram_passes(self):
        sound = probe(diagrams=[diagram(), diagram(slide=5, boxes=9)])
        self.assertEqual(check_render.document_findings(sound), [])
        self.assertEqual(check_render.render_findings(sound, '375 px light'), [])

    def test_each_fault_at_a_size_is_reported_with_the_size_and_slide(self):
        faults = {'small': {'small': ['<text.sub> "26 minutes"'], 'smallest': 8.4},
                  'outside': {'outside': ['<text.lbl> "saves files to"']},
                  'overlaps': {'overlaps': ['<text.name> "A" and <text.sub> "B"']},
                  'spills': {'spills': ['<text.name> "Download every package again"']}}
        for name, change in faults.items():
            with self.subTest(fault=name):
                found = check_render.render_findings(probe(diagrams=[diagram(**change)]), '375 px light')
                self.assertEqual(len(found), 1, found)
                self.assertTrue(found[0].startswith('375 px light: slide 3: the diagram'), found[0])
        self.assertIn('renders at 8.4 px', check_render.render_findings(
            probe(diagrams=[diagram(small=['<text> "x"'], smallest=8.4)]), '375 px light')[0])

    def test_each_fault_at_any_size_is_reported_once(self):
        for name, change in {'unnamed': {'named': False}, 'slanted': {'slanted': 2}, 'crowded': {'boxes': 10}}.items():
            with self.subTest(fault=name):
                found = check_render.document_findings(probe(diagrams=[diagram(**change)]))
                self.assertEqual(len(found), 1, found)
                self.assertIn('slide 3: the diagram', found[0])
                self.assertEqual(check_render.render_findings(probe(diagrams=[diagram(**change)]), '375 px light'), [])

    def test_a_deck_with_no_picture_or_too_many_slides_is_a_note(self):
        four = [slide('A plain statement of the finding', n=i) for i in range(1, 5)]
        self.assertEqual(len(check_render.deck_notes(probe(slides=four))), 1)
        self.assertIn('no slide has a diagram', check_render.deck_notes(probe(slides=four))[0])
        self.assertEqual(check_render.deck_notes(probe(slides=four[:3])), [])
        self.assertEqual(check_render.deck_notes(probe(slides=four[:3] + [dict(four[3], figure=True)])), [])
        many = [dict(slide('A plain statement of the finding', n=i), figure=True) for i in range(1, 14)]
        self.assertEqual(check_render.deck_notes(probe(slides=many[:12])), [])
        self.assertIn('13 slides', check_render.deck_notes(probe(slides=many))[0])


class DocumentTests(unittest.TestCase):
    def test_clean_probe_passes(self):
        self.assertEqual(check_render.document_findings(probe()), [])
        self.assertEqual(check_render.render_findings(probe(), '375 px light'), [])

    def test_each_document_fault_is_reported(self):
        faults = {
            'samples': {'samples': 2},
            'sample title': {'title': check_render.SAMPLE_TITLE},
            'no title': {'title': ''},
            'external': {'external': ['https://cdn.example.com/chart.js']},
            'contrast': {'contrast': 5.49, 'accent': '#ff5a36'},
            'counter': {'barText': '1 / 15\nLight / dark'},
            'theme': {'hasTheme': False},
            'no slides': {'slides': []},
        }
        for name, change in faults.items():
            with self.subTest(fault=name):
                self.assertEqual(len(check_render.document_findings(probe(**change))), 1)

    def test_boundaries_that_pass(self):
        self.assertEqual(check_render.document_findings(probe(contrast=5.5)), [])
        fonts = ['https://fonts.googleapis.com/css2?family=Figtree', 'https://fonts.gstatic.com/s/figtree/x.woff2']
        for font in fonts:
            with self.subTest(font=font):
                self.assertIn(font, check_render.document_findings(probe(external=[font]))[0])

    def test_headline_may_take_three_lines_at_1280_and_no_more(self):
        three, four = dict(slide('A long headline', n=2), lines=3), dict(slide('A longer one', n=3), lines=4)
        found = check_render.render_findings(probe(slides=[three, four]), '1280 px light', desktop=True)
        self.assertEqual(len(found), 1)
        self.assertIn('slide 3', found[0])
        self.assertEqual(check_render.render_findings(probe(slides=[four]), '375 px light'), [])

    def test_tall_slide_is_a_note(self):
        fits, tall = dict(slide('Fits the window', n=1), height=808), dict(slide('Too tall', n=2), height=809)
        notes = check_render.tall_slides(probe(slides=[fits, tall]))
        self.assertEqual(len(notes), 1)
        self.assertIn('slide 2', notes[0])

    def test_sound_decisions_pass(self):
        sound = probe(decisions=[decision(), decision(id='D2', anchor='D2', options=3, costed=3, copyable=3)])
        self.assertEqual(check_render.document_findings(sound), [])

    def test_lettered_option_boundary(self):
        for count, expected in ((26, []), (27, ['up to 26 lettered options'])):
            with self.subTest(count=count):
                findings = check_render.decision_findings(probe(decisions=[decision(options=count, costed=count, copyable=count)]))
                self.assertEqual(len(findings), len(expected))
                if expected:
                    self.assertIn(expected[0], findings[0])

    def test_each_decision_fault_is_reported(self):
        faults = {
            'no id': [decision(id='')],
            'same id twice': [decision(), decision()],
            'one option': [decision(options=1, costed=1, copyable=1)],
            'no recommendation': [decision(recommended=0)],
            'two recommendations': [decision(recommended=2)],
            'without a copy control': [decision(copyable=1)],
            'out of order': [decision(id='D2', anchor='D2')],
            'an option without a cost': [decision(costed=1)],
            'a slide without the id as its anchor': [decision(anchor='')],
            'a slide anchored to another id': [decision(anchor='D40')],
        }
        for name, decisions in faults.items():
            with self.subTest(fault=name):
                self.assertEqual(len(check_render.document_findings(probe(decisions=decisions))), 1)
        self.assertEqual(len(check_render.document_findings(probe(decisions=[decision()], reportId=''))), 1)

    def test_a_placeholder_id_on_a_decision_fails(self):
        for stand_in in ('D?1', 'D?', '?', 'D??', 'd?2', 'TBD', 'todo', 'DX', 'Dn', 'D', 'D-TBD', 'TBD-1', 'TBD1', 'D-TODO'):
            with self.subTest(id=stand_in):
                # With or without an anchor: the one finding is the placeholder, never the missing anchor.
                for anchor in ('', stand_in):
                    waiting = probe(decisions=[decision(id=stand_in, anchor=anchor), decision(id='D2', anchor='D2')])
                    found = check_render.document_findings(waiting)
                    self.assertEqual(len(found), 1, found)
                    self.assertIn(f'decision {stand_in}: the id is a placeholder', found[0])
                    self.assertIn('Assign D1, D2 and so on', found[0])

    def test_a_placeholder_id_in_the_text_fails(self):
        # A decision slide that shows its own placeholder id is reported once, for the decision.
        own = dict(slide('Should fork builds run the tests at all?', 'D?1 Yes, they should.', n=4, decision=True), ids=['D?1'])
        found = check_render.document_findings(probe(slides=[own], decisions=[decision(id='D?1', anchor='')]))
        self.assertEqual(len(found), 1, found)
        self.assertIn('decision D?1: the id is a placeholder', found[0])
        def said(text):
            return check_render.document_findings(probe(slides=[slide('Reuse saved packages to cut the build', text)]))
        for text in ('The second question, D?2, waits on the first.', 'See D? for the choice.', '(D?1) is still open', 'D?? is still open', 'One (D?) is open.',
                     'D?1 and D?12 are open.'):
            with self.subTest(text=text):
                found = said(text)
                self.assertEqual(len(found), 1, found)
                self.assertIn('names a placeholder decision id (D?', found[0])
        self.assertIn('(D?1, D?12)', said('D?1 and D?12 are open.')[0])
        for text in ('D41 waits on D43.', 'Is the fault in the SSD? It is not.', 'Why did the build pass on CD?',
                     'Did it copy to drive D?', 'ID? Not needed.',
                     'Why not option D? It costs more.', 'It sits on a slow disk (an SSD?), so it lags.'):
            with self.subTest(text=text):
                self.assertEqual(said(text), [])

    def test_render_faults_name_the_size_and_slide(self):
        found = check_render.render_findings(probe(
            scrolls=True, scrollWidth=412, wide=[{'slide': 3, 'what': '<table.table> "Step"'}],
            cut=[{'slide': 1, 'what': '<h1> "NodeModulesInstallationOrchestrator"'}],
            chartText=[{'slide': 5, 'what': '<text> "Azure Static Web Apps"'}]), '375 px dark')
        self.assertEqual(len(found), 4)
        self.assertTrue(all(line.startswith('375 px dark') for line in found))
        self.assertIn('slide 1: text runs off the screen', found[2])
        self.assertIn('slide 5', found[3])


class CommandTests(unittest.TestCase):
    def run_script(self, *args, env=None):
        return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, env=env)

    def test_missing_file_cannot_run(self):
        done = self.run_script('/nonexistent/readout.html')
        self.assertEqual(done.returncode, 2)
        self.assertIn('no such file', done.stderr)

    def test_missing_browser_cannot_run_and_says_nothing_was_rendered(self):
        with tempfile.TemporaryDirectory() as empty:
            done = self.run_script(str(TEMPLATE), '--out', empty, env={'PATH': empty})
        self.assertEqual(done.returncode, 2)
        self.assertIn('nothing was rendered', done.stderr)

    def test_canonical_policy_passes_and_ambiguous_metadata_fails_before_launch(self):
        html = clean_template()
        pragma = 'http-equiv="Content-Security-Policy"'
        policy_tag = next(line for line in html.splitlines() if pragma in line)
        with tempfile.TemporaryDirectory() as directory:
            page = Path(directory) / 'policy.html'
            page.write_text(html)
            self.assertEqual(check_render.standalone_findings(page), [])
            for variant, broken in (
                ('empty first content', html.replace(pragma, f'{pragma} content=""')),
                ('valueless first content', html.replace(pragma, f'{pragma} content')),
                ('duplicate pragma', html.replace(pragma, f'http-equiv="default-style" {pragma}')),
                ('duplicate policy metadata', html.replace(policy_tag, f'{policy_tag}\n{policy_tag}')),
                ('duplicate policy outside the head', html.replace('</body>', f'{policy_tag}\n</body>')),
                ('duplicate directive', html.replace("default-src 'none';", "default-src 'none'; default-src 'none';")),
            ):
                with self.subTest(variant=variant):
                    page.write_text(broken)
                    # These fixtures have no external resources. A nonexistent
                    # browser path also makes any attempt to launch fail the test.
                    findings, notes = check_render.check(
                        page, None, binary=str(Path(directory) / 'must-not-launch'), screenshots=False)
                    self.assertEqual(len(findings), 1, findings)
                    self.assertIn('ambiguous', findings[0])
                    self.assertEqual(notes, [])


@unittest.skipUnless(shutil.which('agent-browser'), 'agent-browser CLI is unavailable')
class RenderTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='readout-tests-')
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def check(self, html, *args):
        page = self.root / 'page.html'
        page.write_text(html)
        return subprocess.run([sys.executable, str(SCRIPT), str(page), *args],
                              capture_output=True, text=True)

    def browser(self, html, fragment=''):
        page = self.root / 'interactive.html'
        page.write_text(html)
        browser = check_render.Browser(shutil.which('agent-browser'))
        self.addCleanup(browser.close)
        browser.run('open', 'about:blank')
        browser.run('set', 'viewport', '375', '812')
        browser.run('set', 'media', 'light', 'reduced-motion')
        browser.run('open', page.as_uri() + fragment)
        return browser

    def test_neutral_deck_captures_each_section_at_both_sizes_and_themes(self):
        shots = self.root / 'shots'
        done = self.check(clean_template(), '--strict-copy', '--out', str(shots))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        for width in (375, 1280):
            for theme in ('light', 'dark'):
                for section in range(1, 6):
                    self.assertTrue(list(shots.glob(f'{width}-{theme}-{section:02d}*.png')))

    def test_breakage_is_reported_even_when_wording_lint_is_disabled(self):
        html = clean_template().replace('href="#return-policy"', 'href="#missing-source"', 1)
        html = html.replace('</head>', '''
          <link rel="preconnect" href="https://fonts.gstatic.com">
          <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Figtree">
          <style>@import "missing.css";</style>
          </head>''')
        html = html.replace('<figcaption>', '''
          <img alt="" srcset="data:image/gif;base64,R0lGODlhAQABAAAAACw= 1x,https://example.invalid/image.png 2x">
          <div style="width:900px;height:4px;background:URL(local.png)"></div>
          <figcaption>''')
        html = html.replace('aria-describedby="route-desc"', 'aria-describedby="wrong"')
        html = html.replace("if (e.key === 'ArrowRight' || e.key === 'PageDown')", "if (e.key === 'x')")
        done = self.check(html, '--no-copy', '--no-screenshots')
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        for expected in ('#missing-source', 'fonts.gstatic.com', 'fonts.googleapis.com',
                         'missing.css', 'image.png', 'local.png', 'scrolls sideways',
                         'ArrowRight is not handled', 'role="img"'):
            self.assertIn(expected, done.stdout)

    def test_checker_flags_broken_option_activation(self):
        html = clean_template().replace("copyText(button, status, value, true);",
                                        "void button;")
        done = self.check(html, '--no-copy', '--no-screenshots')
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn('activating the first Copy answer button by keyboard did not copy', done.stdout)

    def test_combined_reply_keeps_deck_order_and_survives_clipboard_failure(self):
        browser = self.browser(clean_template(), '#D2')
        self.assertEqual(browser.eval('document.querySelector(":target").id'), 'D2')
        self.assertFalse(browser.eval('document.querySelector("#reply").matches(":popover-open")'))
        self.assertTrue(browser.eval('document.querySelector(".copy-reply").disabled'))
        browser.eval("""window.writes = [];
            Object.defineProperty(navigator, 'clipboard', {configurable: true, value: {
                writeText: async text => window.writes.push(text)
            }}); true""")
        browser.run('press', 'Tab')
        self.assertTrue(browser.eval('document.activeElement.matches("#D2 input[type=radio]")'))
        browser.run('press', 'ArrowRight')
        self.assertEqual(browser.eval('document.getElementById("reply-text").value'), 'library-hours D2: B')

        browser.eval('location.hash = "D1"; true')
        self.assertEqual(browser.eval('document.querySelector(":target").id'), 'D1')
        browser.run('press', 'Tab')
        self.assertTrue(browser.eval('document.activeElement.matches("#D1 input[type=radio]")'))
        browser.run('press', 'Space')
        both = 'library-hours D1: A\nlibrary-hours D2: B'
        self.assertEqual(browser.eval('document.getElementById("reply-text").value'), both)

        browser.run('focus', '#D1 .reply-jump')
        browser.run('press', 'Enter')
        self.assertTrue(browser.eval('document.activeElement.matches(".reply-close")'))
        browser.run('press', 'Tab')
        browser.run('press', 'Tab')
        self.assertTrue(browser.eval('document.activeElement.matches(".copy-reply")'))
        browser.run('press', 'Enter')
        self.assertEqual(browser.eval('window.writes'), [both])
        browser.run('press', 'Escape')
        self.assertTrue(browser.eval('document.activeElement.matches("#D1 .reply-jump")'))
        self.assertFalse(browser.eval('document.querySelector("#reply").matches(":popover-open")'))

        browser.run('focus', '#D1 input:checked')
        browser.run('press', 'ArrowRight')
        changed = 'library-hours D1: B\nlibrary-hours D2: B'
        self.assertEqual(browser.eval('document.getElementById("reply-text").value'), changed)
        browser.run('focus', '#D1 .option:first-child button.copy-answer')
        browser.run('press', 'Enter')
        self.assertEqual(browser.eval('window.writes'), [both, 'library-hours D1: A'])
        self.assertEqual(browser.eval('document.getElementById("reply-text").value'), changed)

        browser.run('focus', '#D1 .clear-choice')
        browser.run('press', 'Space')
        partial = 'library-hours D2: B'
        self.assertEqual(browser.eval('document.getElementById("reply-text").value'), partial)
        browser.run('focus', '#D1 .reply-jump')
        browser.run('press', 'Space')
        browser.run('focus', '.copy-reply')
        browser.run('press', 'Enter')
        self.assertEqual(browser.eval('window.writes'), [both, 'library-hours D1: A', partial])

        for clipboard in ("{writeText: () => Promise.reject(new Error('denied'))}", '{}', 'undefined'):
            with self.subTest(clipboard=clipboard):
                browser.eval(f"Object.defineProperty(navigator, 'clipboard', {{value: {clipboard}}}); true")
                browser.run('focus', '.copy-reply')
                browser.run('press', 'Enter')
                self.assertEqual(browser.eval("""(() => {
                    const field = document.activeElement;
                    const rect = field.getBoundingClientRect();
                    return [field.matches('#reply-text[readonly]'),
                            rect.top >= 0 && rect.bottom <= innerHeight,
                            field.value.slice(field.selectionStart, field.selectionEnd)];
                })()"""), [True, True, partial])
        browser.run('press', 'Escape')
        self.assertFalse(browser.eval('document.querySelector("#reply").matches(":popover-open")'))
        self.assertTrue(browser.eval('document.activeElement.matches("#D1 .reply-jump")'))
        browser.run('press', 'Enter')
        browser.run('focus', '.reply-close')
        browser.run('press', 'Enter')
        self.assertFalse(browser.eval('document.querySelector("#reply").matches(":popover-open")'))
        self.assertTrue(browser.eval('document.activeElement.matches("#D1 .reply-jump")'))

    def test_missing_notice_and_policy_fail_preflight(self):
        html = clean_template()
        notice = (SKILL / 'NOTICE').read_text()
        for broken, expected in (
            (html.replace(notice, ''), 'missing the complete bundled MIT notice'),
            (html.replace('http-equiv="Content-Security-Policy"', 'data-policy="ignored"'), 'offline Content Security Policy'),
            (html.replace("default-src 'none'", "default-src 'self'"), 'offline Content Security Policy'),
        ):
            with self.subTest(expected=expected):
                done = self.check(broken, '--no-copy', '--no-screenshots')
                self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
                self.assertIn(expected, done.stdout)

    def test_hidden_and_faded_content_fail(self):
        html = clean_template().replace('<main id="report"', '<main aria-hidden="true" id="report"')
        html = html.replace('</style>', '''
          .slide { opacity: .05; }
          </style>''')
        done = self.check(html, '--no-copy', '--no-screenshots')
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn('the report main landmark is hidden', done.stdout)
        # Keep the report in the accessibility tree to isolate CSS fading.
        done = self.check(html.replace(' aria-hidden="true" id="report"', ' id="report"'),
                          '--no-copy', '--no-screenshots')
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn('slide or its heading is hidden or nearly transparent', done.stdout)

    def test_tab_checks_reachability_without_inferring_focus_visibility(self):
        transparent = clean_template().replace(
            '</style>', '#theme:focus-visible { outline-color: transparent; }</style>')
        browser = self.browser(transparent)
        self.assertEqual(check_render.focus_findings(browser, '375 px light'), [])
        self.assertEqual(browser.eval('getComputedStyle(document.activeElement).outlineColor'),
                         'rgba(0, 0, 0, 0)')
        browser = self.browser(transparent.replace('id="theme"', 'id="theme" tabindex="-1"'))
        self.assertTrue(any('Tab did not reach the theme button' in finding
                            for finding in check_render.focus_findings(browser, '375 px light')))

    def test_clipped_text_and_overlapping_tiny_diagram_labels_fail(self):
        html = clean_template().replace('</style>', '''
          .s-answer .lede { white-space: nowrap; }
          .dg .lbl { font-size: 6px; }
          </style>''')
        html = html.replace('x="269" y="141">Closed', 'x="94" y="141">Closed')
        done = self.check(html, '--no-copy', '--no-screenshots')
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        for finding in ('text runs off the screen', 'has text on top of other text', 'renders at'):
            self.assertIn(finding, done.stdout)

    def test_wide_diagram_and_mobile_table_stay_usable(self):
        html = clean_template().replace('<figure class="diagram">', '''
          <figure class="diagram wide"><div class="frame" tabindex="0" role="region" aria-label="Return routes">''')
        html = html.replace('viewBox="0 0 340 240"', 'viewBox="0 0 960 240"')
        html = html.replace('</svg>\n        <figcaption>', '</svg></div>\n        <figcaption>')
        html = html.replace('<div class="src">', '''
          <table class="table"><thead><tr><th scope="col">Place</th><th scope="col">Receipt</th></tr></thead>
            <tbody><tr><th scope="row">Desk</th><td data-label="Receipt">Immediate</td></tr></tbody></table>
          <div class="src">''')
        done = self.check(html, '--no-copy', '--no-screenshots')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        browser = self.browser(html)
        browser.run('focus', '.diagram.wide .frame')
        browser.run('press', 'ArrowRight')
        browser.run('wait', '--fn', 'document.activeElement.scrollLeft > 0')
        self.assertEqual(browser.eval('getComputedStyle(document.querySelector("td"), "::before").content'),
                         '"Receipt: "')
        # A non-overlay scrollbar can occupy part of the 375px viewport.
        self.assertEqual(browser.eval('window.innerWidth'), 375)
        self.assertEqual(browser.eval('document.documentElement.scrollWidth'),
                         browser.eval('document.documentElement.clientWidth'))

    def test_invalid_opening_and_duplicate_anchor_fail(self):
        html = clean_template().replace('<p class="say">Use', '<p class="say" data-reader-question>Use')
        html = html.replace('id="evidence"', 'id="return-policy"')
        done = self.check(html, '--no-copy', '--no-screenshots')
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn('duplicate anchor', done.stdout)
        self.assertIn('reader question must be a single paragraph', done.stdout)

    def test_screenshot_write_failure_is_an_execution_error(self):
        out = self.root / 'blocked'
        out.write_text('sentinel')
        done = self.check(clean_template(), '--out', str(out))
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
        self.assertIn('could not run', done.stderr)
        self.assertEqual(out.read_text(), 'sentinel')

    def test_wording_is_advice_unless_requested_as_a_gate(self):
        html = clean_template().replace('The desk issues receipts during opening hours', 'Overview')
        html = html.replace('Use the desk if you need a receipt as soon as you return the book.',
                            'Why visit the desk? It gives you a receipt as soon as you return the book.')
        for flags, status, expected in (((), 0, 'NOTE: Copy:'),
                                        (('--strict-copy',), 1, 'question the reader cannot answer')):
            with self.subTest(flags=flags):
                done = self.check(html, *flags, '--no-screenshots')
                self.assertEqual(done.returncode, status, done.stdout + done.stderr)
                self.assertIn(expected, done.stdout)


if __name__ == '__main__':
    unittest.main()

"""Company events when /api/timeline fails (competitive-advantage branch, 2026-12-17).

`sectionHTML()` in ui/timeline.js declared `const failed` (the sources that did not answer) in the same function that
calls the imported `failed()` from ui/states.js for a whole-request failure. A `const` is hoisted with its temporal
dead zone, so the error branch read the local before it was initialised and threw instead of drawing "Company events
did not load ... Try again". Found by reading the code on 2026-12-17 (the defect was first noted on live main on
2026-12-07); the test reproduces it in JavaScriptCore with the page's own module.
"""

from __future__ import annotations

import json

from tests.test_frontend_v2_stage0 import V2, _run

JS = V2 / "js"


def _failed_section(tmp_path, err_message):
    return _run(tmp_path, f"""
      globalThis.console = globalThis.console || {{ log() {{}}, warn() {{}}, error() {{}} }};
      const T = await import('{(JS / "ui/timeline.js").as_posix()}');
      const D = await import('{(JS / "core/dom.js").as_posix()}');
      Object.assign(T._test.state, {{ sym: 'AAPL', started: true, loading: false, data: null, items: [],
        err: {{ message: {json.dumps(err_message)} }} }});
      let html = null, threw = null;
      try {{ html = D.toString(T._test.sectionHTML('AAPL')); }} catch (e) {{ threw = String(e); }}
      print(JSON.stringify({{ html, threw }}));
    """)


def test_a_failed_timeline_request_draws_its_error_state_instead_of_throwing(tmp_path):
    got = _failed_section(tmp_path, "The server did not answer")
    assert got["threw"] is None, "sectionHTML threw: {}".format(got["threw"])
    h = got["html"]
    assert 'id="tl-h">Company events</h2>' in h
    assert "The server did not answer. The rest of the page is unaffected." in h
    assert "data-tl-retry" in h, "the failed state offers Try again"


def test_a_partial_answer_still_lists_the_sources_that_did_not_answer(tmp_path):
    # the renamed local must still drive the partial-failure note, so the fix cannot silently drop it
    got = _run(tmp_path, f"""
      globalThis.console = globalThis.console || {{ log() {{}}, warn() {{}}, error() {{}} }};
      const P = await import('{(JS / "core/prefs.js").as_posix()}');
      P.setTimezone('America/New_York');
      const T = await import('{(JS / "ui/timeline.js").as_posix()}');
      const D = await import('{(JS / "core/dom.js").as_posix()}');
      const types = T.TYPES.map(([id, label]) => ({{ id, label, count: 0, state: id === 'news' ? 'failed' : 'ok',
        failed: id === 'news' ? 'The news source did not answer.' : null, absent: null, reach: null, partial: null,
        empty: 'None.', dates: 'Dated.', source: 'Somewhere.' }}));
      const d = {{ available: true, ticker: 'AAPL', days: 90, since: '2026-09-18', today: '2026-12-17',
        built_at: '2026-12-17T15:00:00+00:00', type: 'all', page: 1, per: 50, pages: 1, total: 0, events: [],
        types, complete: false, answered: 5, notes: [] }};
      Object.assign(T._test.state, {{ sym: 'AAPL', started: true, loading: false, data: d, items: [], err: null, kind: 'all' }});
      print(JSON.stringify({{ html: D.toString(T._test.sectionHTML('AAPL')) }}));
    """)
    h = got["html"]
    assert "Not every source answered. News: The news source did not answer." in h
    assert "The entries below are from the other 5 sources." in h

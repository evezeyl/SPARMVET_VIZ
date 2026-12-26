"""What the drawing sign says, and when it says nothing (item 657): `app/src/www/drawing_sign.js` run on a stand-in page, without a browser and with a clock of
the test's own. The node program is the one the `playwright` package brings; nothing of a browser is started. The real page: `test_drawing_sign_browser.py`.

MUTATIONS each test is made to see: a click that sends nothing still counts as waiting (the old `shiny:inputchanged`); the connection's loss not remembered;
the finished output not told to the script (the name of a drawn figure stays).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_drawing_sign_script.py -q
"""
import importlib.util
import json
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "src" / "www" / "drawing_sign.js"

# The stand-in page: only what the script touches. `run(seconds)` moves the clock; `said()` is what the sign shows, "" when it shows nothing.
PAGE = """
const fs = require('fs');
function mk(tag) {
  const e = {tag, children: [], className: '', textContent: '', hidden: false, attrs: {}, id: '',
    appendChild(c) { c.parentNode = e; e.children.push(c); return c; }, removeChild(c) { e.children = e.children.filter(x => x !== c); },
    setAttribute(k, v) { e.attrs[k] = v; }, getAttribute(k) { return e.attrs[k]; }, getClientRects() { return [1]; },
    classList: {set: new Set(), toggle(n, on) { on ? this.set.add(n) : this.set.delete(n); }},
    querySelectorAll(sel) { return e.children.filter(c => c.className === sel.slice(1)); }, querySelector() { return null; }};
  return e;
}
let T = 100000; const handlers = {}; let tick, observed;
global.Date = {now: () => T};
const body = mk('body'), holder = mk('div'), figure = mk('div');
global.document = {readyState: 'complete', body, createElement: mk, getElementById: id => id === 'spv_drawing_notes' ? holder : figure, querySelectorAll: () => []};
const on = (n, f) => n.split(' ').forEach(k => (handlers[k] = handlers[k] || []).push(f));
const sent = [];
global.window = {jQuery: () => ({on}), addEventListener: (t, f) => on('dom:' + t, f), setInterval: f => { tick = f; },
                 Shiny: {shinyapp: {sendInput: values => sent.push(values)}}};
global.MutationObserver = class { constructor(f) { observed = f; } observe() {} };
eval(fs.readFileSync(process.argv[1], 'utf8'));
const fire = (n, e = {}) => (handlers[n] || []).forEach(f => f(e));
const click = () => fire('dom:click');
const send = values => window.Shiny.shinyapp.sendInput(values);
const run = s => { for (let i = 0; i < s; i++) { T += 1000; tick(); } };
const said = () => {
  const box = body.children[0];
  if (!box.classList.set.has('spv-drawing-shown')) return '';
  return box.children.filter(r => !r.hidden).map(r => r.children.map(c => c.textContent).join('')).join(' | ');
};
const note = (id, name) => {
  const n = mk('span'); n.className = 'spv-drawing-note'; n.attrs = {'data-output': id, 'data-name': name, 'data-rows': '5'};
  holder.appendChild(n); observed();
};
const heard = () => body.children[0].children.filter(r => !r.hidden).map(r => r.children.filter(c => !c.attrs['aria-hidden']).map(c => c.textContent).join('')).join(' | ');
const out = [];
"""


def on_the_page(steps: str) -> list:
    spec = importlib.util.find_spec("playwright")      # the package is only found, not imported: this is not a browser test
    assert spec, "the playwright package (a test extra) brings the node program this test runs"
    node = Path(spec.origin).parent / "driver" / "node"
    done = subprocess.run([str(node), "-e", PAGE + steps + "\nprocess.stdout.write(JSON.stringify(out));", str(SCRIPT)], capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


WAITING = "The app is busy. Your click is waiting (10 s)."


def test_a_click_waits_only_when_an_input_leaves_the_page_and_no_longer_than_the_app_is_busy():
    out = on_the_page("""
    click(); fire('shiny:inputchanged', {name: 'reason', value: 'x'}); run(10); out.push(said());      // Shiny drops it: nothing leaves
    click(); send({'.clientdata_output_p_width': 5}); run(10); out.push(said());                     // a size the page reports by itself
    click(); send({reason: 'y'}); run(10); out.push(said(), heard());
    fire('shiny:idle'); run(10); out.push(said());
    """)
    assert out == ["", "", WAITING, "The app is busy. Your click is waiting", ""]


def test_after_a_lost_connection_nothing_is_said_and_a_click_brings_nothing_back():
    out = on_the_page("""
    fire('shiny:recalculating', {target: {id: 'p'}}); note('p', 'First'); click(); send({x: 1}); run(10); out.push(said() !== '');
    fire('shiny:disconnected'); run(10); out.push(said());
    click(); send({x: 2}); run(600); out.push(said());
    fire('shiny:connected'); click(); send({x: 3}); run(10); out.push(said());
    """)
    assert out == [True, "", "", WAITING]


def test_a_figure_is_named_only_while_it_is_drawn():
    out = on_the_page("""
    fire('shiny:recalculating', {target: {id: 'p1'}}); note('p1', 'First'); run(5); out.push(said(), heard());
    fire('shiny:recalculated', {target: {id: 'p1'}}); out.push(said());                    // drawn; the round goes on, no value has arrived
    fire('shiny:recalculating', {target: {id: 'p2'}}); run(300); out.push(said());        // a next figure with no note of its own
    note('p2', 'Second'); run(5); out.push(said());
    """)
    first = "Drawing the figure 'First' (from 5 rows). A large figure can take minutes and others wait. "
    assert out[:4] == [first + "Time passed: 5 s", first, "", ""]
    assert out[4].startswith("Drawing the figure 'Second'")

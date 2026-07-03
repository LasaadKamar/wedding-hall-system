"""
Best-effort keyboard shortcuts.

Streamlit has no native keyboard-event API, so this injects a small script
(via an invisible components.html iframe) that reaches into the parent
document -- same-origin, so this is allowed -- and clicks the matching
Streamlit button by its visible text. A flag on window.parent prevents the
listener from being attached more than once across reruns.
"""
import streamlit.components.v1 as components

_SHORTCUTS_JS = """
<script>
(function() {
    if (window.parent.__wh_kbd_installed) { return; }
    window.parent.__wh_kbd_installed = true;

    function clickByText(doc, matcher) {
        var buttons = doc.querySelectorAll('button');
        for (var i = 0; i < buttons.length; i++) {
            var t = (buttons[i].innerText || '').trim();
            if (matcher(t)) { buttons[i].click(); return true; }
        }
        return false;
    }

    window.parent.document.addEventListener('keydown', function(e) {
        var doc = window.parent.document;
        var active = doc.activeElement;
        var typing = active && (active.tagName === 'INPUT' || active.tagName === 'TEXTAREA');

        if (e.key === 'Escape') {
            clickByText(doc, function(t) { return t.indexOf('إغلاق') !== -1; });
            return;
        }

        if (typing) { return; }

        if (e.key === 'ArrowLeft') {
            clickByText(doc, function(t) { return t === '◀'; });
        } else if (e.key === 'ArrowRight') {
            clickByText(doc, function(t) { return t === '▶'; });
        } else if (e.key === 't' || e.key === 'T') {
            clickByText(doc, function(t) { return t.indexOf('اليوم') !== -1; });
        } else if (e.key === 'n' || e.key === 'N') {
            clickByText(doc, function(t) { return t.indexOf('حجز جديد') !== -1; });
        } else if (e.key === 'f' || e.key === 'F') {
            var input = doc.querySelector('input[placeholder*="بحث"]');
            if (input) { e.preventDefault(); input.focus(); }
        } else if ((e.key === 'p' || e.key === 'P') && (e.ctrlKey || e.metaKey)) {
            e.preventDefault();
            window.parent.print();
        }
    });
})();
</script>
"""


def inject_keyboard_shortcuts():
    components.html(_SHORTCUTS_JS, height=0, width=0)

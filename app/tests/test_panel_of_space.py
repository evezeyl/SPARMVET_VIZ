"""The left panel is shown in its own user space only, also while the server cannot draw (`app/modules/panel_of_space.py`). Headless; the page's side is
`test_frames_during_opening_browser.py`.

MUTATIONS each test is made to see: the render returns the panel as it is, for one user space or for all; the panel drawn for one space carries another's name.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_panel_of_space.py -q
"""
import pytest

from app.modules import frame_widths
from app.modules.panel_of_space import COMING_LINE, HOME_CENTRE
from app.tests.test_left_sidebar_redraw_wiring import draw, go_to, home      # noqa: F401  (`home` is the fixture)


@pytest.mark.parametrize("space", [frame_widths.HOME, frame_widths.BLUEPRINT, frame_widths.GALLERY, frame_widths.TEST_LAB])
def test_the_left_panel_says_which_user_space_it_is_for_and_has_a_line_for_the_others(home, space):      # noqa: F811
    go_to(home, space)
    rendered = draw(home).get_html_string()
    here = f"(input.sidebar_nav || &apos;Home&apos;) == &apos;{space}&apos;"
    assert rendered.count("data-display-if=") == 2 and COMING_LINE in rendered
    assert f'data-display-if="{here}"' in rendered and f'data-display-if="!({here})"' in rendered


def test_the_shell_holds_every_centre_output_of_home_in_a_panel_of_home_only():
    from htmltools import TagList

    from app.src.ui import app_ui
    page = TagList(app_ui).render()["html"]
    wrapper = f'data-display-if="(input.sidebar_nav || &apos;{frame_widths.HOME}&apos;) == &apos;{frame_widths.HOME}&apos;"'
    start = page.index(wrapper)
    end = page.index('id="dynamic_tabs"')
    for name in HOME_CENTRE:
        assert page.count(f'id="{name}"') == 1 and start < page.index(f'id="{name}"') < end, name

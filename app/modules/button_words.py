"""The words of the buttons of the audit entry, in ONE place (walk W4).

A notice or a sentence that tells the user which button to press takes the word from here, never writes it again: the notice "press Add" while the button said "Confirm and add" was two
copies that had drifted apart. A test (`app/tests/test_button_words.py`) reads the sources and fails when a sentence of the app spells one of these buttons itself.

PROVISIONAL (the builder's words): the labels "Try", "Discard", "+ Add"; "Confirm and add" is D-0782 point 2.

Pure: no Shiny, no file. Consumed by: app/modules/audit_add.py, audit_try.py, step_bar.py, renamed_keys.py, app/handlers/trial_handlers.py, filter_and_audit_handlers.py.
If deleted: those modules do not import.

# @deps
# provides: constant:ADD_LABEL, constant:TRY_LABEL, constant:DISCARD_LABEL, constant:FILTER_ADD_LABEL
# consumed_by: app/modules/audit_add.py, app/modules/audit_try.py, app/modules/step_bar.py, app/modules/renamed_keys.py, app/handlers/trial_handlers.py, app/handlers/filter_and_audit_handlers.py, app/tests/test_button_words.py
# @end_deps
"""
ADD_LABEL = "Confirm and add"        # the button at each pending place that writes the step (D-0782 point 2)
TRY_LABEL = "Try"                    # the button of the step bar
DISCARD_LABEL = "Discard"            # ends a trial without writing anything
FILTER_ADD_LABEL = "+ Add"           # the button of the Filters panel that stages a condition row

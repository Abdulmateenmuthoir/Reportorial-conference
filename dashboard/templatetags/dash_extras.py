"""Helpers for the generic content tables.

One list template serves every model in the registry, so it needs to read a
field whose name is only known at render time.
"""

from django import template

register = template.Library()


@register.filter
def get_attr(obj, name):
    """Read `name` off `obj`, preferring the human-readable form.

    For a field with choices Django generates `get_<field>_display`, which is
    what the team should see: "Economic Empowerment", not "empowerment".
    """
    display = getattr(obj, f'get_{name}_display', None)
    if callable(display):
        return display()

    value = getattr(obj, name, '')
    if callable(value):
        value = value()
    return value

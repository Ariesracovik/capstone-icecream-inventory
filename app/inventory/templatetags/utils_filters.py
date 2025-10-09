from django import template

register = template.Library()

@register.filter
def pluck(list_of_dicts, key):
    """
    Extracts a list of values for a given key from a list of dictionaries.
    """
    return [d.get(key) for d in list_of_dicts]

@register.filter
def title_case(value):
    """
    Converts a snake_case string to Title Case.
    """
    if isinstance(value, str):
        return value.replace("_", " ").title()
    return value
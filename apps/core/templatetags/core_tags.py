"""Custom template tags and filters for UI formatting and form rendering."""
from django import template

register = template.Library()


@register.filter
def format_minutes(total_minutes):
    """Format an integer minute count into a compact human-readable string."""
    try:
        minutes = int(total_minutes or 0)
    except (TypeError, ValueError):
        return "0m"

    if minutes <= 0:
        return "0m"
    hours, rem = divmod(minutes, 60)
    if hours and rem:
        return f"{hours}h {rem}m"
    if hours:
        return f"{hours}h"
    return f"{rem}m"


@register.filter
def hours_from_minutes(total_minutes):
    """Convert integer minutes to decimal hours rounded to 1 decimal place."""
    try:
        minutes = int(total_minutes or 0)
    except (TypeError, ValueError):
        return "0.0"
    return f"{minutes / 60:.1f}"


@register.filter
def widget_type(bound_field):
    """Return the widget class name in lowercase for template field rendering."""
    return bound_field.field.widget.__class__.__name__.lower()


@register.simple_tag(takes_context=True)
def is_nav_active(context, *namespaces):
    """Return 'active' CSS class when the current URL namespace matches any target."""
    active_ns = context.get("active_namespace", "")
    return "active" if active_ns in namespaces else ""

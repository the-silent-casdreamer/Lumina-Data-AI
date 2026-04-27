import json
from django import template

register = template.Library()

@register.filter
def jsonify(object):
    return json.dumps(object)

@register.filter
def get_item(dictionary, key):
    if hasattr(dictionary, 'get'):
        return dictionary.get(key)
    return ""

@register.filter
def truncate_dict(dictionary, length=30):
    val = str(dictionary)[:length]
    return val + "..." if len(str(dictionary)) > length else val

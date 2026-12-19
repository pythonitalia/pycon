import re

from django.template.defaultfilters import linebreaksbr

from markdownify.templatetags.markdownify import markdownify

LIST_TAG_WHITESPACE = re.compile(r"\s*(</?(?:ul|ol|li)>)\s*")


def markdown_to_html(text: str) -> str:
    # Without this, linebreaksbr adds a <br> next to every list tag.
    html = LIST_TAG_WHITESPACE.sub(r"\1", markdownify(text))
    return linebreaksbr(html, autoescape=False)

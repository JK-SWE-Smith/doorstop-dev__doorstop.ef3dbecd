# SPDX-License-Identifier: LGPL-3.0-only

"""Functions to publish documents and items."""

import os
import textwrap

from doorstop import common, settings
from doorstop.core.publishers.base import BasePublisher, format_level
from doorstop.core.types import iter_items

log = common.logger(__name__)


class TextPublisher(BasePublisher):
    """Text publisher."""

    def __init__(self, obj, ext):
        """Initialize the text publisher.
        
        :param obj: Item, Document, or list of Items to publish
        :param ext: file extension for output
        """
        self.obj = obj
        self.ext = ext
        super().__init__(obj, ext)

    def create_matrix(self, directory):
        """No traceability matrix for text."""
        return None

    def create_index(self, directory, index=None, extensions=('.html',),
        tree=None):
        """No index for text."""
        return None

    def format_attr_list(self, item, linkify):
        """No attribute lists for text."""
        return ""

    def format_item_link(self, item, linkify=True):
        """No links for text."""
        return str(item)

    def format_label_links(self, label, links, linkify):
        """No links for text."""
        return label

    def format_links(self, items, linkify, to_html=False):
        """No links for text."""
        return ""

    def table_of_contents(self, linkify=None, obj=None):
        """No table of contents text."""
        return None

    def lines(self, obj, **_):
        """Yield lines for a text report.

        :param obj: Item, list of Items, or Document to publish
        :param indent: number of spaces to indent text
        :param width: maximum line length

        :return: iterator of lines of text

        """
        if obj is None:
            obj = self.obj
        
        # Get settings
        indent = getattr(settings, 'PUBLISH_INDENT', None)
        width = getattr(settings, 'PUBLISH_WIDTH', None)
        
        if indent is None:
            indent = 0
        if width is None:
            width = settings.WRAP_WIDTH
        
        # Handle iter_items from doorstop.core.types
        if callable(getattr(obj, 'iter_items', None)):
            items = obj.iter_items()
        elif isinstance(obj, list):
            items = iter_items(obj)
        else:
            items = [obj]
        
        for item in items:
            # Yield header with item UID
            yield "{}{}".format(" " * indent, item.uid)
            
            # Yield text content
            text = item.text
            if text:
                for line in self._chunks(text, indent=indent, width=width):
                    yield line
            
            # Yield references if any
            refs = self.format_references(item)
            if refs:
                for line in refs.splitlines():
                    yield "{}{}".format(" " * indent, line)

    def format_ref(self, item):
        """Format an external reference in text."""
        ref = item.ref
        if ref:
            return "[{}]".format(ref)
        return ""

    def format_references(self, item):
        """Format an external reference in text."""
        ref = self.format_ref(item)
        if ref:
            return "Ref: {}".format(ref)
        return ""

    def _chunks(self, text, indent=0, width=75):
        """Yield wrapped lines of text.
        
        :param text: text to wrap
        :param indent: number of spaces to indent
        :param width: maximum line length
        
        :return: iterator of wrapped lines
        """
        if not text:
            return
        
        prefix = " " * indent
        # Use textwrap to wrap the text
        wrapper = textwrap.TextBox(width=width - indent)
        wrapped = textwrap.fill(text, width=width - indent)
        
        for line in wrapped.splitlines():
            yield "{}{}".format(prefix, line)

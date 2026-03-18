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
        super().__init__(obj, ext)
        self.indent = 8
        self.width = 79

    def create_matrix(self, directory):
        """No traceability matrix for text."""

    def create_index(self, directory, index=None, extensions=(".html",), tree=None):
        """No index for text."""

    def format_attr_list(self, item, linkify):
        """No attribute lists for text."""

    def format_item_link(self, item, linkify=True):
        """No links for text."""

    def format_label_links(self, label, links, linkify):
        """No links for text."""

    def format_links(self, items, linkify, to_html=False):
        """No links for text."""

    def table_of_contents(self, linkify=None, obj=None):
        """No table of contents text."""

    def lines(self, obj, **_):
        """Yield lines for a text report.

        :param obj: Item, list of Items, or Document to publish
        :param indent: number of spaces to indent text
        :param width: maximum line length

        :return: iterator of lines of text

        """
        # Allow override of indent and width via kwargs
        indent = _.get('indent', self.indent)
        width = _.get('width', self.width)
    
        # Iterate through items
        for item in iter_items(obj):
            # Format the item header
            header = "Item {}".format(item.uid)
            yield from self._chunks(header)
        
            # Format the item text
            if item.text:
                yield from self._chunks(item.text)
        
            # Format references if present
            if item.references:
                ref_text = self.format_references(item)
                yield from self._chunks(ref_text)
        
            # Add an empty line between items
            yield ""

    def format_ref(self, item):
        """Format an external reference in text."""
        if settings.CHECK_REF:
            ref = item.find_ref()
            if ref:
                path, line = ref
                path = path.replace("\\", "/")  # always use unix-style paths
                if line:
                    return "Reference: {p} (line {line})".format(p=path, line=line)
                else:
                    return "Reference: {p}".format(p=path)
        else:
            path = item.ref
            path = path.replace("\\", "/")  # always use unix-style paths
            return "Reference: {p}".format(p=path)

    def format_references(self, item):
        """Format an external reference in text."""
        if settings.CHECK_REF:
            ref = item.find_references()
            text_refs = []
            for ref_item in ref:
                path, line = ref_item
                path = path.replace("\\", "/")  # always use unix-style paths
                if line:
                    text_refs.append("{p} (line {line})".format(p=path, line=line))
                else:
                    text_refs.append("{p}".format(p=path))
            return "Reference: {}".format(", ".join(ref for ref in text_refs))
        else:
            references = item.references
            text_refs = []
            for ref_item in references:
                path = ref_item["path"]
                path = path.replace("\\", "/")  # always use unix-style paths
                text_refs.append("'{p}'".format(p=path))
            return "Reference: {}".format(", ".join(text_ref for text_ref in text_refs))

    def _chunks(self, text):
        """Yield wrapped lines of text."""
        yield from textwrap.wrap(
            text,
            self.width,
            initial_indent=" " * self.indent,
            subsequent_indent=" " * self.indent,
        )

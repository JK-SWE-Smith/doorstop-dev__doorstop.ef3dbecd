# SPDX-License-Identifier: LGPL-3.0-only

"""Abstract interface to publishers."""

import os
from abc import ABCMeta, abstractmethod
from re import compile as re_compile
from typing import Any, Dict

from markdown import markdown

from doorstop import common
from doorstop.common import DoorstopError
from doorstop.core.template import get_template
from doorstop.core.types import is_tree

log = common.logger(__name__)


class BasePublisher(metaclass=ABCMeta):
    """Abstract base class for publishers.

    All functions marked as @abstractmethod must be defined by the publisher
    class.

    All other functions are standard and _can_ be overridden _if needed_.
    """

    def __init__(self, obj, ext):
        """Initialize publisher class."""
        self.obj = obj
        self.ext = ext
        self._linkify = None
        self._index = None
        self._matrix = None
        self._path = None
        self._template = None
        self._assets_path = None

    def setup(self, linkify, index, matrix):
        """Check and store linkfy, index and matrix settings."""
        self._linkify = linkify
        self._index = index
        self._matrix = matrix

    def preparePublish(self):
        """Prepare publish.

        Replace this with code that should be run _before_ a document or tree
        is published.
        """
        pass

    def publishAction(self, document, path):
        """Publish action.

        Replace this with code that should be run _for each_ document
        _during_ publishing.
        """
        pass

    def concludePublish(self):
        """Conclude publish.

        Replace this with code that should be run _after_ a document or tree
        is published.
        """
        pass

    @abstractmethod
    def table_of_contents(self, linkify=None, obj=None):
        """Yield lines for a table of contents.

        :param linkify: turn links into hyperlinks
        :param obj: Item, list of Items, or Document to publish

        :return: iterator of lines of text

        """
        pass

    @abstractmethod
    def lines(self, obj, **kwargs):
        """Yield lines for a report.

        :param obj: Item, list of Items, or Document to publish
        :param linkify: turn links into hyperlinks

        :return: iterator of lines of text

        """
        pass

    @abstractmethod
    def create_index(self, directory, index=None, extensions=('.html',),
        tree=None):
        """Create an index of all files in a directory.

        :param directory: directory for index
        :param index: filename for index
        :param extensions: file extensions to include
        :param tree: optional tree to determine index structure

        """
        pass

    def create_matrix(self, directory):
        """Create a traceability table."""
        pass

    @abstractmethod
    def format_attr_list(self, item, linkify):
        """Create an attribute list for a heading."""
        pass

    @abstractmethod
    def format_ref(self, item):
        """Format an external reference."""
        pass

    @abstractmethod
    def format_references(self, item):
        """Format an external reference."""
        pass

    @abstractmethod
    def format_links(self, items, linkify):
        """Format a list of linked items."""
        pass

    @abstractmethod
    def format_item_link(self, item, linkify=True):
        """Format an item link."""
        pass

    @abstractmethod
    def format_label_links(self, label, links, linkify):
        """Join a string of label and links with formatting."""
        pass

    def get_line_generator(self):
        """Return the lines generator for the class."""
        return None

    def setPath(self, path):
        """Set the export path of the tree and/or document."""
        self._path = path

    def getDocumentPath(self):
        """Get the export path of the individual document."""
        return self._path

    def processTemplates(self, template):
        """Retrieve the template and its path."""
        if template:
            self._template = get_template(template)
        return self._template

    def getAssetsPath(self):
        """Get the assets path of the individual document."""
        return self._assets_path

    def getTemplate(self):
        """Get the template."""
        return self._template

    def getIndex(self):
        """Get the index flag."""
        return self._index

    def getMatrix(self):
        """Get the matrix flag."""
        return self._matrix

    def getLinkify(self):
        """Get the linkify flag."""
        return self._linkify

    def process_lists(self, line, next_line):
        """Process lists in the line. Intended for LaTeX and HTML publishers."""
        pass

    def _check_for_list_end(self, line, next_line, block, list_type):
        """Check if the list has ended."""
        pass


def extract_prefix(document):
    """Return the document prefix."""
    return document.prefix


def extract_uid(item):
    """Return the item uid."""
    if item:
        return item.uid
    else:
        return None


def format_level(level):
    """Convert a level to a string and keep zeros if not a top level."""
    text = str(level)
    if text.endswith(".0") and len(text) > 3:
        text = text[:-2]
    return text


def get_document_attributes(obj, is_html=False, extensions=None):
    """Try to get attributes from document."""
    doc_attributes = {}
    doc_attributes["name"] = "doc-" + obj.prefix
    doc_attributes["title"] = "Test document for development of _Doorstop_"
    doc_attributes["ref"] = "-"
    doc_attributes["by"] = "-"
    doc_attributes["major"] = "-"
    doc_attributes["minor"] = ""
    doc_attributes["copyright"] = "Doorstop"
    try:
        attribute_defaults = obj.__getattribute__("_attribute_defaults")
    except AttributeError:
        attribute_defaults = None
    if attribute_defaults:
        if "doc" in attribute_defaults:
            if "name" in attribute_defaults["doc"]:
                # Name should only be set if it is not empty.
                if attribute_defaults["doc"]["name"] != "":
                    doc_attributes["name"] = attribute_defaults["doc"]["name"]
            if "title" in attribute_defaults["doc"]:
                doc_attributes["title"] = attribute_defaults["doc"]["title"]
            if "ref" in attribute_defaults["doc"]:
                doc_attributes["ref"] = attribute_defaults["doc"]["ref"]
            if "by" in attribute_defaults["doc"]:
                doc_attributes["by"] = attribute_defaults["doc"]["by"]
            if "major" in attribute_defaults["doc"]:
                doc_attributes["major"] = attribute_defaults["doc"]["major"]
            if "minor" in attribute_defaults["doc"]:
                doc_attributes["minor"] = attribute_defaults["doc"]["minor"]
            if "copyright" in attribute_defaults["doc"]:
                doc_attributes["copyright"] = attribute_defaults["doc"]["copyright"]
    # Check output format. If html we need go convert from markdown.
    if is_html:
        # Only convert title and copyright.
        doc_attributes["title"] = markdown(
            doc_attributes["title"], extensions=extensions
        )
        doc_attributes["copyright"] = markdown(
            doc_attributes["copyright"], extensions=extensions
        )

    return doc_attributes

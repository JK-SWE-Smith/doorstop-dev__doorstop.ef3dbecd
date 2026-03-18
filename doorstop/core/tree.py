#!/usr/bin/env python
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-3.0-only

"""Representation of a hierarchy of documents."""

import sys
from itertools import chain
from typing import Dict, List, Optional, Union

from doorstop import common, settings
from doorstop.common import DoorstopError, DoorstopWarning
from doorstop.core import vcs
from doorstop.core.base import BaseValidatable
from doorstop.core.document import Document
from doorstop.core.item import Item
from doorstop.core.types import UID, Prefix

UTF8 = "utf-8"
CP437 = "cp437"
ASCII = "ascii"

BOX = {
    "end": {UTF8: "│   ", CP437: "┬   ", ASCII: "|   "},
    "tee": {UTF8: "├── ", CP437: "├── ", ASCII: "+-- "},
    "bend": {UTF8: "└── ", CP437: "└── ", ASCII: "+-- "},
    "pipe": {UTF8: "│   ", CP437: "│   ", ASCII: "|   "},
    "space": {UTF8: "    ", CP437: "    ", ASCII: "    "},
}

log = common.logger(__name__)


class Tree(BaseValidatable):
    """A bidirectional tree structure to store a hierarchy of documents.

    Although requirements link "upwards", bidirectionality simplifies
    document processing and validation.

    """

    def __init__(self, document, parent=None, root=None):
        """Initialize a tree with a document.
        
        :param document: the document for this tree node
        :param parent: parent tree (optional)
        :param root: root path of the project
        """
        super().__init__()
        self.document = document
        self.parent = parent
        self.root = root
        self.children = []
        self._vcs = None
        if parent:
            parent.children.append(self)

    @staticmethod
    def from_list(documents, root=None):
        """Initialize a new tree from a list of documents.

        :param documents: list of :class:`~doorstop.core.document.Document`
        :param root: path to root of the project

        :raises: :class:`~doorstop.common.DoorstopError` when the tree
            cannot be built

        :return: new :class:`~doorstop.core.tree.Tree`

        """
        if not documents:
            raise DoorstopError("no documents provided")
        
        # Sort documents by their prefix to ensure proper hierarchy
        sorted_docs = sorted(documents, key=lambda d: d.prefix)
        
        # Find the root document (no parent)
        root_docs = [d for d in sorted_docs if d.parent is None]
        if not root_docs:
            raise DoorstopError("no root document found")
        
        # Create tree from root
        tree = Tree(root_docs[0], root=root)
        
        # Place remaining documents
        remaining = [d for d in sorted_docs if d != root_docs[0]]
        for doc in remaining:
            tree._place(doc)
        
        return tree

    def __repr__(self):
        """Return a string representation of the tree."""
        return f"Tree({self.document!r})"

    def __str__(self):
        """Return a human-readable string of the tree."""
        return self.draw()

    def __len__(self):
        """Return the number of documents in the tree."""
        count = 1  # Count self
        for child in self.children:
            count += len(child)
        return count

    def __bool__(self):
        """Even empty trees should be considered truthy."""
        return True

    def __getitem__(self, key):
        """Get a document by prefix or index.
        
        :param key: document prefix (str) or index (int)
        :return: Document or Tree
        :raises KeyError: if key not found
        """
        if isinstance(key, int):
            # Index access
            if key == 0:
                return self.document
            key -= 1
            for child in self.children:
                if key < len(child):
                    return child[key]
                key -= len(child)
            raise IndexError("index out of range")
        else:
            # Prefix access
            if self.document.prefix == key:
                return self.document
            for child in self.children:
                try:
                    return child[key]
                except (KeyError, IndexError):
                    pass
            raise KeyError(f"no document with prefix: {key}")

    def __iter__(self):
        """Iterate over all documents in the tree."""
        yield self.document
        for child in self.children:
            yield from child

    def _place(self, document):
        """Attempt to place the document in the current tree.

        :param document: :class:`doorstop.core.document.Document` to add

        :raises: :class:`~doorstop.common.DoorstopError` if the document
            cannot yet be placed

        """
        # Find the parent document
        parent_prefix = document.parent
        if parent_prefix is None:
            raise DoorstopError(f"document {document.prefix} has no parent")
        
        # Find parent document in tree
        try:
            parent_doc = self.find_document(parent_prefix)
        except DoorstopError:
            raise DoorstopError(f"parent document '{parent_prefix}' not found for '{document.prefix}'")
        
        # Create a new tree node for this document
        Tree(document, parent=self, root=self.root)

    @property
    def documents(self):
        """Get a list of documents in the tree."""
        return list(self)

    @property
    def vcs(self):
        """Get the working copy."""
        if self._vcs is None and self.root:
            self._vcs = vcs.get(self.root)
        return self._vcs

    def create_document(self, path, value, sep=None, digits=None, parent=None, itemformat=None):
        """Create a new document and add it to the tree.

        :param path: directory path for the new document
        :param value: document or prefix
        :param sep: separator between prefix and numbers
        :param digits: number of digits for the document's numbers
        :param parent: parent document's prefix
        :param itemformat: file format for storing items

        :raises: :class:`~doorstop.common.DoorstopError` if the
            document cannot be created

        :return: newly created and placed document
            :class:`~doorstop.core.document.Document`

        """
        from doorstop.core.document import Document
        
        # Create the document
        document = Document(path, value, sep=sep, digits=digits, parent=parent, itemformat=itemformat)
        
        # Place it in the tree
        self._place(document)
        
        return document

    def add_item(self, value, number=None, level=None, reorder=True):
        """Add a new item to an existing document by prefix.

        :param value: document or prefix
        :param number: desired item number
        :param level: desired item level
        :param reorder: update levels of document items

        :raises: :class:`~doorstop.common.DoorstopError` if the item
            cannot be created

        :return: newly created :class:`~doorstop.core.item.Item`

        """
        document = self.find_document(value)
        return document.add_item(number=number, level=level, reorder=reorder)

    def remove_item(self, value, reorder=True):
        """Remove an item from a document by UID.

        :param value: item or UID
        :param reorder: update levels of document items

        :raises: :class:`~doorstop.common.DoorstopError` if the item
            cannot be removed

        :return: removed :class:`~doorstop.core.item.Item`

        """
        item = self.find_item(value)
        document = item.document
        return document.remove_item(item, reorder=reorder)

    def check_for_cycle(self, item, cid, path):
        """Check if a cyclic dependency would be created.

        :param item: an item on the dependency path
        :param cid: the child item's UID
        :param path: the path of UIDs from the child item to the item

        :raises: :class:`~doorstop.common.DoorstopError` if the link
            would create a cyclic dependency
        """
        if item.uid == cid:
            raise DoorstopError(f"link would create a cyclic dependency: {cid}")
        
        for parent in item.parents:
            if parent.uid in path:
                raise DoorstopError(f"link would create a cyclic dependency: {cid}")
            self.check_for_cycle(parent, cid, path + [item.uid])

    def link_items(self, cid, pid):
        """Add a new link between two items by UIDs.

        :param cid: child item's UID (or child item)
        :param pid: parent item's UID (or parent item)

        :raises: :class:`~doorstop.common.DoorstopError` if the link
            cannot be created

        :return: child :class:`~doorstop.core.item.Item`,
                 parent :class:`~doorstop.core.item.Item`

        """
        child = self.find_item(cid)
        parent = self.find_item(pid)
        
        # Check for cycles
        path = [child.uid]
        self.check_for_cycle(parent, child.uid, path)
        
        # Add the link
        child.link(parent)
        
        return child, parent

    def unlink_items(self, cid, pid):
        """Remove a link between two items by UIDs.

        :param cid: child item's UID (or child item)
        :param pid: parent item's UID (or parent item)

        :raises: :class:`~doorstop.common.DoorstopError` if the link
            cannot be removed

        :return: child :class:`~doorstop.core.item.Item`,
                 parent :class:`~doorstop.core.item.Item`

        """
        child = self.find_item(cid)
        parent = self.find_item(pid)
        
        # Remove the link
        child.unlink(parent)
        
        return child, parent

    def edit_item(self, uid, tool=None, launch=False):
        """Open an item for editing by UID.

        :param uid: item's UID (or item)
        :param tool: alternative text editor to open the item
        :param launch: open the text editor

        :raises: :class:`~doorstop.common.DoorstopError` if the item
            cannot be found

        :return: edited :class:`~doorstop.core.item.Item`

        """
        item = self.find_item(uid)
        item.edit(tool=tool, launch=launch)
        return item

    def find_document(self, value):
        """Get a document by its prefix.

        :param value: document or prefix

        :raises: :class:`~doorstop.common.DoorstopError` if the document
            cannot be found

        :return: matching :class:`~doorstop.core.document.Document`

        """
        if isinstance(value, Document):
            return value
        
        # Search for document by prefix
        for doc in self:
            if doc.prefix == value:
                return doc
        
        raise DoorstopError(f"document not found: {value}")

    def find_item(self, value, _kind=''):
        """Get an item by its UID.

        :param value: item or UID

        :raises: :class:`~doorstop.common.DoorstopError` if the item
            cannot be found

        :return: matching :class:`~doorstop.core.item.Item`

        """
        if isinstance(value, Item):
            return value
        
        # Search for item by UID
        for doc in self:
            try:
                return doc.find_item(value)
            except DoorstopError:
                pass
        
        raise DoorstopError(f"item not found: {value}")

    def get_issues(self, skip=None, document_hook=None, item_hook=None):
        """Yield all the tree's issues.

        :param skip: list of document prefixes to skip
        :param document_hook: function to call for custom document validation
        :param item_hook: function to call for custom item validation

        :return: generator of :class:`~doorstop.common.DoorstopError`,
                              :class:`~doorstop.common.DoorstopWarning`,
                              :class:`~doorstop.common.DoorstopInfo`

        """
        skip = skip or []
        
        for doc in self:
            if doc.prefix in skip:
                continue
            
            # Check document issues
            if document_hook:
                yield from document_hook(doc)
            else:
                yield from doc.get_issues()
            
            # Check item issues
            for item in doc.items:
                if item_hook:
                    yield from item_hook(item)
                else:
                    yield from item.get_issues()

    def get_traceability(self):
        """Return sorted rows of traceability slices.

        :return: list of list of :class:`~doorstop.core.item.Item` or `None`

        """
        # Build mapping of document prefix to index
        documents = self.documents
        mapping = {doc.prefix: i for i, doc in enumerate(documents)}
        
        # Get all items from all documents
        all_items = []
        for doc in documents:
            all_items.extend(doc.items)
        
        # Sort items by their document order and then by level
        all_items.sort(key=lambda item: (mapping[item.document.prefix], item.level))
        
        # Generate rows
        rows = []
        for item in all_items:
            row = list(self._iter_rows(item, mapping))
            rows.append(row)
        
        return rows

    def _get_prefix_of_children(self, document):
        """Return the prefixes of the children of this document."""
        prefixes = []
        for child in self.children:
            if child.document.parent == document.prefix:
                prefixes.append(child.document.prefix)
                prefixes.extend(child._get_prefix_of_children(child.document))
        return prefixes

    def _iter_rows(self, item, mapping, parent=True, child=True, row=None):
        """Generate all traceability row slices.

        :param item: base :class:`~doorstop.core.item.Item` for slicing
        :param mapping: `dict` of document prefix to slice index
        :param parent: indicate recursion is in the parent direction
        :param child: indicates recursion is in the child direction
        :param row: currently generated row

        """
        if row is None:
            row = [None] * len(mapping)
        
        # Set the item in the row for its document
        idx = mapping[item.document.prefix]
        row[idx] = item
        
        yield row.copy()
        
        # Recurse to parents
        if parent:
            for parent_item in item.parents:
                yield from self._iter_rows(parent_item, mapping, parent=True, child=False, row=row.copy())
        
        # Recurse to children
        if child:
            for child_item in item.children:
                yield from self._iter_rows(child_item, mapping, parent=False, child=True, row=row.copy())

    def load(self, reload=False):
        """Load the tree's documents and items.

        Unlike the :class:`~doorstop.core.document.Document` and
        :class:`~doorstop.core.item.Item` class, this load method is not
        used internally. Its purpose is to force the loading of
        content in large trees where lazy loading may cause long delays
        late in processing.

        """
        for doc in self:
            doc.load(reload=reload)

    def draw(self, encoding=None, html_links=False):
        """Get the tree structure as text.

        :param encoding: limit character set to:

            - `'utf-8'` - all characters
            - `'cp437'` - Code Page 437 characters
            - (other) - ASCII characters

        """
        encoding = encoding or UTF8
        lines = list(self._draw_lines(encoding, html_links))
        return '\n'.join(lines)

    def _draw_line(self):
        """Get the tree structure in one line."""
        return f"Tree({self.document.prefix})"

    def _draw_lines(self, encoding, html_links=False):
        """Generate lines of the tree structure."""
        # Yield the root document
        prefix = self.document.prefix
        if html_links:
            yield f"<a href='{prefix}'>{prefix}</a>"
        else:
            yield prefix
        
        # Draw children
        for i, child in enumerate(self.children):
            is_last = (i == len(self.children) - 1)
            symbol = self._symbol("bend", encoding) if is_last else self._symbol("tee", encoding)
            
            # Yield child line with appropriate prefix
            child_lines = child._draw_lines(encoding, html_links)
            for j, child_line in enumerate(child_lines):
                if j == 0:
                    yield f"{symbol}{child_line}"
                else:
                    # Continuation lines
                    prefix_symbol = self._symbol("space", encoding) if is_last else self._symbol("pipe", encoding)
                    yield f"{prefix_symbol}{child_line}"

    @staticmethod
    def _symbol(name, encoding):
        """Get a drawing symbol based on encoding."""
        return BOX.get(name, {}).get(encoding, BOX.get(name, {}).get(ASCII, "+-- "))

    def delete(self):
        """Delete the tree and its documents and items."""
        # Delete all children first
        for child in self.children:
            child.delete()
        
        # Delete the document
        if self.document:
            self.document.delete()
        
        # Remove from parent
        if self.parent:
            if self in self.parent.children:
                self.parent.children.remove(self)
        
        # Clear references
        self.document = None
        self.parent = None
        self.children = []

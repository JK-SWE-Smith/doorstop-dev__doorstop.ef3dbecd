# SPDX-License-Identifier: LGPL-3.0-only

"""Finding external references."""

import linecache
import os
import re

from doorstop import common, settings
from doorstop.common import DoorstopError

log = common.logger(__name__)


# SPDX-License-Identifier: LGPL-3.0-only

"""Finding external references."""

import linecache
import os
import re

from doorstop import common, settings
from doorstop.common import DoorstopError

log = common.logger(__name__)


class ReferenceFinder:
    """Finds files referenced from an Item."""

    @staticmethod
    def find_ref(ref, tree, item_path):
        """Get the external file reference and line number.

        :raises: :class:`~doorstop.common.DoorstopError` when no
            reference is found

        :return: relative path to file or None (when no reference
            set),
            line number (when found in file) or None (when found as
            filename) or None (when no reference set)

        """
        if not ref:
            return None, None

        # Check if reference contains a line number (e.g., "file.py:10")
        line = None
        if ':' in ref:
            ref, line_str = ref.rsplit(':', 1)
            if line_str.isdigit():
                line = int(line_str)

        # Get the root path from the tree
        root = tree.root if tree else None

        # Try to find the file reference
        try:
            ref_path, found_line = ReferenceFinder.find_file_reference(
                ref, root, tree, item_path
            )
            # Use found line if no explicit line was specified
            if line is None:
                line = found_line
            return ref_path, line
        except DoorstopError:
            # If not found as a file, check if it's a document reference
            if ref in tree.index:
                return None, None
            raise

    @staticmethod
    def find_file_reference(ref_path, root, tree, item_path, keyword=None):
        """Find the external file reference.

        :raises: :class:`~doorstop.common.DoorstopError` when no
            reference is found

        :return: Tuple (ref_path, line) when reference is found

        """
        if not ref_path:
            raise DoorstopError("No reference path provided")

        # Normalize the reference path
        ref_path = os.path.normpath(ref_path)

        # If we have a root, try to resolve the path relative to it
        if root:
            # Try relative to root
            full_path = os.path.join(root, ref_path)
            if os.path.isfile(full_path):
                line = ReferenceFinder._find_keyword_in_file(full_path, keyword) if keyword else None
                return ref_path, line

            # Try relative to item's directory
            item_dir = os.path.dirname(item_path)
            full_path = os.path.join(root, item_dir, ref_path)
            if os.path.isfile(full_path):
                rel_path = os.path.relpath(full_path, root)
                line = ReferenceFinder._find_keyword_in_file(full_path, keyword) if keyword else None
                return rel_path, line

        # Try as absolute path
        if os.path.isfile(ref_path):
            line = ReferenceFinder._find_keyword_in_file(ref_path, keyword) if keyword else None
            return ref_path, line

        # Search in the tree for the file
        if tree:
            for document in tree.documents.values():
                for item in document.items:
                    if hasattr(item, 'file') and item.file:
                        item_file = os.path.join(document.root, item.file)
                        if os.path.isfile(item_file):
                            if os.path.basename(item_file) == os.path.basename(ref_path):
                                rel_path = os.path.relpath(item_file, root) if root else item_file
                                line = ReferenceFinder._find_keyword_in_file(item_file, keyword) if keyword else None
                                return rel_path, line

        raise DoorstopError("Reference not found: {}".format(ref_path))

    @staticmethod
    def _find_keyword_in_file(filepath, keyword):
        """Find a keyword in a file and return the line number.

        :param filepath: path to the file to search
        :param keyword: keyword to search for

        :return: line number where keyword is found, or None

        """
        if not keyword:
            return None

        # Use linecache to read the file
        lines = linecache.getlines(filepath)
        for i, line in enumerate(lines, start=1):
            if keyword in line:
                return i

        return None

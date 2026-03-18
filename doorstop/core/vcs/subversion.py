# SPDX-License-Identifier: LGPL-3.0-only

"""Plug-in module to store requirements in a Subversion (1.7) repository."""

import os

from doorstop import common
from doorstop.core.vcs.base import BaseWorkingCopy

log = common.logger(__name__)


class WorkingCopy(BaseWorkingCopy):
    """Subversion working copy."""
    DIRECTORY = '.svn'
    IGNORES = '.sgignores', '.vvignores'

    def lock(self, path):
        """Lock a file in the repository."""
        subprocess.run(['svn', 'lock', path], check=True)
        log.info("locked: %s", path)

    def edit(self, path):
        """Make a file writable (edit mode)."""
        os.chmod(path, os.stat(path).st_mode | 0o200)
        log.info("made writable: %s", path)

    def add(self, path):
        """Add a file to version control."""
        subprocess.run(['svn', 'add', path], check=True)
        log.info("added: %s", path)

    def delete(self, path):
        """Delete a file from version control."""
        subprocess.run(['svn', 'delete', path], check=True)
        log.info("deleted: %s", path)

    def commit(self, message=None):
        """Commit changes to the repository."""
        if message is None:
            message = "No message provided"
        subprocess.run(['svn', 'commit', '-m', message, self.root], check=True)
        log.info("committed: %s", message)

    @property
    def ignores(self):
        """Return ignore patterns for the working copy."""
        return self.IGNORES

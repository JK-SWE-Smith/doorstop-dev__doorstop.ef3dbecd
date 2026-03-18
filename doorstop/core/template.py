# SPDX-License-Identifier: LGPL-3.0-only

"""Functions to apply templates to documents."""

import os

from yaml import safe_load

from doorstop import common
from doorstop.common import DoorstopError
from doorstop.core import Document
from doorstop.core.types import is_tree

HTMLTEMPLATE = "doorstop"
INDEX = "index.html"
MATRIX = "traceability.csv"

REQUIRED_LATEX_PACKAGES = {
    "inputenc": None,
    "amsmath": None,
    "ulem": None,
    "longtable": None,
    "fancyvrb": None,
    "xr-hyper": None,
    "hyperref": ["unicode", "colorlinks"],
    "zref-user": None,
    "zref-xr": None,
}

log = common.logger(__name__)


def get_template(obj, path, ext, template):
    """Return the correct template.

    Return correct template according to the published type.
    If a template has been specified, use that. Otherwise, use doorstop's
    built-in templates.

    Create the output folder and template folder.
    """
    # Determine which template to use
    if template:
        # Use the provided template
        template_name = template
    else:
        # Use built-in templates based on extension
        if ext == ".html":
            template_name = HTMLTEMPLATE
        elif ext == ".tex":
            template_name = "latex"
        else:
            # Default to HTML template
            template_name = HTMLTEMPLATE

    # Create output folder if it doesn't exist
    if not os.path.exists(path):
        os.makedirs(path)

    # Create template folder if it doesn't exist
    template_folder = os.path.join(path, template_name)
    if not os.path.exists(template_folder):
        os.makedirs(template_folder)

    return template_name


def read_template_data(assets_dir, template):
    """Read the template data file and return the data."""
    try:
        template_data_file = os.path.abspath(
            os.path.join(assets_dir, "..", "template", "%s.yml" % template)
        )
        with open(template_data_file, "r") as f:
            template_data = safe_load(f)
    except Exception as ex:
        msg = "Template data load '{}' failed: {}".format(template_data_file, ex)
        raise DoorstopError(msg)
    return template_data


def check_latex_template_data(template_data, filename=None):
    """Check that all required packages have been defined in template data."""
    # Check basics first.
    if not isinstance(template_data, dict):
        log.error(
            "There seems to be a problem with the template configuration file '{}'.".format(
                filename
            )
        )
        raise DoorstopError(
            "There seems to be a problem with the template configuration file '{}'.".format(
                filename
            )
        )
    if "usepackage" not in template_data:
        log.error(
            "There is no dictionary of packages in the template configuration file '{}'.".format(
                filename
            )
        )
        raise DoorstopError(
            "There is no list of packages in the template configuration file '{}'.".format(
                filename
            )
        )
    if not isinstance(template_data["usepackage"], dict):
        log.error(
            "The 'usepackage' data in the configuration file is not a dictionary '{}'.".format(
                filename
            )
        )
        raise DoorstopError(
            "The 'usepackage' data in the configuration file is not a dictionary '{}'.".format(
                filename
            )
        )

    # Iterate over all required packages.
    for package, options in REQUIRED_LATEX_PACKAGES.items():
        if package not in template_data["usepackage"]:
            log.error(
                "%s is a required package. Please add it to the template configuration file.",
                package,
            )
            raise DoorstopError(
                "%s is a required package. Please add it to the template configuration file."
                % package,
            )
        if options:
            for option in options:
                if option not in template_data["usepackage"][package]:
                    log.error(
                        "%s is a required option for the %s package. Please add it to the template configuration file.",
                        option,
                        package,
                    )
                    raise DoorstopError(
                        "%s is a required option for the %s package. Please add it to the template configuration file."
                        % (option, package)
                    )

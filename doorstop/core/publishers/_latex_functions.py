# SPDX-License-Identifier: LGPL-3.0-only

"""Functions to publish LaTeX documents."""

import re

from doorstop import common, settings

log = common.logger(__name__)


def _add_comment(wrapper, text):
    """Add comments to the .tex output file in a pretty way."""
    wrapper.append("%" * 80)
    words = text.split(" ")
    line = "%"
    for word in words:
        if len(line) + len(word) <= 77:
            line += " %s" % word
        else:
            line += " " * (79 - len(line)) + "%"
            wrapper.append(line)
            line = "% " + word
    line += " " * (79 - len(line)) + "%"
    wrapper.append(line)
    wrapper.append("%" * 80)

    return wrapper


def _latex_convert(line):
    """Single string conversion for LaTeX."""
    #############################
    ## Fix all special characters.
    #############################
    # Replace $.
    line = re.sub("\\$", "\\\\$", line)
    # Replace &.
    line = re.sub("&", "\\\\&", line)
    #############################
    ## Fix BOLD and ITALICS and Strikethrough.
    #############################
    # Replace **.
    line = re.sub("\\*\\*(.*?)\\*\\*", "\\\\textbf{\\1}", line)
    # Replace __.
    line = re.sub("__(.*?)__", "\\\\textbf{\\1}", line)
    # Replace *.
    line = re.sub("\\*(.*?)\\*", "\\\\textit{\\1}", line)
    # Replace _.
    line = re.sub(r"_(?<!\\_)(.*?)_(?<!\\_)", "\\\\textit{\\1}", line)
    # Replace ~~.
    line = re.sub("~~(.*?)~~", "\\\\sout{\\1}", line)
    #############################
    ## Fix manual heading levels
    #############################
    if settings.PUBLISH_BODY_LEVELS:
        star = ""
    else:
        star = "*"
    # Replace ######.
    line = re.sub(
        "###### (.*)",
        "\\\\subparagraph" + star + "{\\1 \\\\textbf{NOTE: This level is too deep.}}",
        line,
    )
    # Replace #####.
    line = re.sub("##### (.*)", "\\\\subparagraph" + star + "{\\1}", line)
    # Replace ####.
    line = re.sub("#### (.*)", "\\\\paragraph" + star + "{\\1}", line)
    # Replace ###.
    line = re.sub("### (.*)", "\\\\subsubsection" + star + "{\\1}", line)
    # Replace ##.
    line = re.sub("## (.*)", "\\\\subsection" + star + "{\\1}", line)
    # Replace #.
    line = re.sub("# (.*)", "\\\\section" + star + "{\\1}", line)
    return line


def _typeset_latex_image(image_match, line, block):
    """Typeset images."""
    image_title, image_path = image_match[0]
    # Check for title. If not found, alt_text will be used as caption.
    title_match = re.findall(r'(.*)\s+"(.*)"', image_path)
    if title_match:
        image_path, image_title = title_match[0]
    # Make a safe label.
    label = "fig:{l}".format(l=re.sub("[^0-9a-zA-Z]+", "", image_title))
    # Make the string to replace!
    replacement = (
        r"\includegraphics[width=0.8\textwidth]{"
        + image_path
        + r"}}\label{{{l}}}\zlabel{{{l}}}".format(l=label)
        + r"\caption{"
        + _latex_convert(image_title)
        + r"}"
    ).replace("\\", "\\\\")
    # Replace with LaTeX format.
    line = re.sub(
        r"!\[(.*)\]\((.*)\)",
        replacement,
        line,
    )
    # Create the figure.
    block.append(r"\begin{figure}[h!]\center")
    block.append(line)
    line = r"\end{figure}"
    return line


def _fix_table_line(line, end_pipes):
    r"""Fix table line.

    Fix each line typeset for tables by adding & for column breaking, \\ for row
    breaking and fixing pipes for tables with outside borders.
    """
    line = re.sub("\\|", "&", line)
    if end_pipes:
        line = re.sub("^\\s*&", "", line)
        line = re.sub("&\\s*$", "\\\\\\\\", line)
    else:
        line = line + "\\\\"
    return line


def _check_for_new_table(table_match, text, i, line, block, table_found,
    header_done, end_pipes):
    """Check for new table.

    Check if a new table is beginning or not. If new table is detected, write
    table header and mark as found.
    """
    if table_match and not table_found:
        # This is a new table
        table_found = True
        # Get the header line (previous line)
        if i > 0:
            header_line = text[i - 1]
            # Extract column count from the header or separator line
            # Count the number of columns by counting pipes
            col_count = line.count('|') + 1 if '|' in line else 1
            
            # Build LaTeX column specification
            cols = "l" * col_count  # Default to left-aligned
            
            # Check for alignment hints in the separator line (next line after header)
            if i + 1 < len(text):
                sep_line = text[i + 1]
                if ':' in sep_line and '-' in sep_line:
                    # Parse alignment from separator line like |:---:| or |---:|
                    cols = ""
                    cells = sep_line.split('|')
                    for cell in cells:
                        cell = cell.strip()
                        if cell:
                            if cell.startswith(':') and cell.endswith(':'):
                                cols += "c"
                            elif cell.endswith(':'):
                                cols += "r"
                            else:
                                cols += "l"
            
            # Write the LaTeX table header
            block.append(r"\begin{table}[h!]")
            block.append(r"\centering")
            block.append(r"\begin{tabular}{" + cols + "}")
            block.append(r"\hline")
    
    return table_found, header_done

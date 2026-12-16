# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Given array of strings return print-ready string
where lines are wrapped. Every line but the first
may have an additional leader (e.g. spaces).
"""


def wrap_text_lines(lines_in: list[str], max_width: int, leader: str) -> str:
    """
    Break up long list of strings into multiple lines
    All but first line have leader in front
    :param lines: Input list of strings
    :param max_width: What is sounds like
    :param leader: Prepended to all but the first line
    :retun: Print ready string with embedded newlines.
    """
    if not lines_in:
        return ''

    lines: list[str] = []
    this_line: list[str] = []
    this_width = 0
    for item in lines_in:
        if this_line and this_width + len(item) > max_width:
            lines.append(', '.join(this_line))
            this_line = []
            this_width = 0
        this_line.append(item)
        this_width += len(item) + 2
    if this_line:
        lines.append(', '.join(this_line))

    return (',\n' + leader).join(lines)

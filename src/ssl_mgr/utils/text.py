# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Text messages with support for ascii, ascii.color, unicode and html
"""
# pylint: disable=too-many-arguments, too-many-positional-arguments
# pylint: disable=missing-function-docstring
# pylint: disable=too-many-locals
# pylint: disable=duplicate-code

import sys
from typing import TextIO
import io

from rich.console import Console
from rich.markup import escape
from rich.terminal_theme import MONOKAI

# ---------- PUBLIC -------------


def make_ascii_stream(target: TextIO | None = None) -> TextIO:
    """
    Construct IO stream for ascii output.

    Uses a new file object on the same file descriptor with closefd=False,
    so when this stream is discarded (e.g. Msg re-initialized) it does
    NOT close the underlying stdout.
    """
    if target is None:
        target = sys.stdout
    target.flush()
    try:
        fileno = target.fileno()
    except (AttributeError, OSError, ValueError):
        return target
    return open(fileno, 'w', encoding='ascii', errors='replace',   # pylint: disable=consider-using-with
                closefd=False, buffering=1)


class Text:
    """
    Test message via rich.
    verb >= message verb level to be output
    """
    def __init__(self, style: str = '', verb: int = 0):
        self.style: str = ''
        self.highlight: bool = False
        self._init_console(style)
        self.verb: int = verb

    def _init_console(self, style: str):
        """
        Set up the rich console
        """
        is_tty = sys.stdout.isatty()
        if style:
            self.style = style

        elif is_tty:
            self.style = 'unicode'
        else:
            self.style = 'ascii'

        match self.style:
            case 'html':
                self.console = Console(file=io.StringIO(), record=True,
                                       highlight=self.highlight, soft_wrap=True)

            case 'unicode':
                self.console = Console(record=False, highlight=self.highlight, soft_wrap=True)

            case 'ascii.color':
                file = make_ascii_stream(sys.stdout)
                self.console = Console(file=file, record=False, highlight=self.highlight, soft_wrap=True)

            case 'ascii':
                file = make_ascii_stream(sys.stdout)
                self.console = Console(file=file, color_system=None, record=False,
                                       highlight=self.highlight, soft_wrap=True)

            case _:
                self.console = Console()

    def get_html(self) -> str:
        """
        rich applies the dark #272822 background color to the <pre> block rather
        than the outer <body>
        """
        data = self.console.export_html(theme=MONOKAI)
        body_style = 'background-color: #272822; color: #f8f8f2; margin:  16px;'
        data = data.replace("<body>", f'<body style={body_style}>', 1)
        return data

    def write_html(self, path: str = ''):
        """
        Write recordd html text to path (or stdout if path is empty)
        """
        if self.style != 'html':
            return

        data = self.get_html()
        if path:
            with open(path, 'w', encoding='utf-8') as fob:
                fob.write(data)
        else:
            sys.stdout.write(data)

    def _msg(self, txt: str, fg: str = '', bold: bool = False):
        """
        Write text string
        For html record it in buffer and use write_html() to flush
        """
        fmt: str = fg
        if bold:
            if fg:
                fmt += ' '
            fmt += 'bold'

        #
        # escape: text such as "[a, b]" must not be treated as rich markup
        #
        content: str = escape(txt)
        if fmt:
            content = f'[{fmt}]{content}[/{fmt}]'

        self.console.print(content, end='')

    def msg(self, txt: str | list[str],
            fg: str = '',
            bold: bool = False,
            adash: bool = False,
            bdash: bool = False,
            level: int = 0):
        """
        Write text string
        For html record it in buffer and use write_html() to flush
        """
        if level > self.verb or not txt:
            return

        txt_list: list[str] = txt if isinstance(txt, list) else [txt]
        txt_list = txt_list_expand_newlines(txt_list)

        dashes: str = ''
        if adash or bdash:
            longest = max_line_length(txt_list)
            dashes = longest * '-' + '\n'

        num_white = len(txt_list[0]) - len(txt_list[0].lstrip())
        lead: str = num_white * ' '
        if adash:
            self._msg(lead + dashes, fg=fg, bold=bold)

        for item in txt_list:
            self._msg(item, fg=fg, bold=bold)

        if bdash:
            self._msg(lead + dashes, fg=fg, bold=bold)


def max_line_length(txt_list: list[str]) -> int:
    """
    Return length of longest line (tabs should be expanded)
    """
    longest: int = 1
    for line in txt_list:
        length = len(line)
        if line[-1] == '\n':
            length -= 1
        longest = max(longest, length)
    return longest


def txt_list_expand_newlines(txt_list: list[str]) -> list[str]:
    """
    List Elements split by newlines expand the list
    Expand tabs to 4 spaces.
    """
    new_list: list[str] = []
    for item in txt_list:
        item_expanded = item.splitlines(keepends=True)
        item_expanded = [row.expandtabs(4) for row in item_expanded]
        new_list += item_expanded
    return new_list

# ---------- PUBLIC -------------


class Msg:
    """
    Public message function
    """
    _text: Text = Text()

    @staticmethod
    def initialize(style: str = '', verb: int = 0):
        Msg._text = Text(style=style, verb=verb)

    @staticmethod
    def msg(txt: str | list[str],
            fg: str = '',
            bold: bool = False,
            adash: bool = False,
            bdash: bool = False,
            level: int = 0):
        Msg._text.msg(txt, fg=fg, bold=bold, adash=adash, bdash=bdash, level=level)

    @staticmethod
    def msg2(front: str, txt: str | list[str],
             fg: str = '',
             fg2: str = '',
             bold: bool = False,
             bold2: bool = False,
             level: int = 0):
        """
        Similar to msg() but
        - no adash/bdash
        - fg/bold applies to front and fg2/bold2 applies to txt
        """
        Msg._text.msg(front, fg=fg, bold=bold, level=level)
        Msg._text.msg(txt, fg=fg2, bold=bold2, level=level)

    @staticmethod
    def write_html(path: str = ''):
        Msg._text.write_html(path=path)

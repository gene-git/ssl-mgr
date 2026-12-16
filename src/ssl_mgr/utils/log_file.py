# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
File logger class
Provides to separate logging facilities:
 one for certbot and one for non-certbot tools.

Each offers log to file, log to stdout and verbose/non-verbose
capabilities. They also provide for additional tags
such as leading spaces,  dashes and warn/info/error.
"""
# pylint: disable=missing-function-docstring
# pylint: disable=too-few-public-methods
from pathlib import Path
import logging
from logging.handlers import RotatingFileHandler

from .text import Msg
from .text import txt_list_expand_newlines
from .text import max_line_length
from .file_tools import make_dir_path


# --------------------------------
#     PRIVATE INTERNAL
#
class NewLineFormatter(logging.Formatter):
    """
    Only add time stamp for start of a log line.
    If no newline then the next log entry has no timestamp
    to avoid having timestamps in middle of a log line.
    """
    def __init__(self, fmt: str | None = None, datefmt: str | None = None):
        super().__init__(fmt=fmt, datefmt=datefmt)

        self.at_line_start: bool = True
        dt_fmt = '%Y-%m-%d %H:%M:%S '

        self.prefix_fmt: logging.Formatter = logging.Formatter("%(asctime)s ", datefmt=dt_fmt)
        self.msg_fmt: logging.Formatter = logging.Formatter("%(message)s", datefmt=dt_fmt)

    def format(self, record: logging.LogRecord) -> str:
        """
        Tracks whether we hit a newline if so we can log date/time
        """
        message: str = self.msg_fmt.format(record)

        formatted: str = ''
        if self.at_line_start:
            formatted = self.prefix_fmt.format(record)
        formatted += message

        self.at_line_start = formatted.endswith("\n")
        return formatted


class FileLog:
    """
    Log to files.
    At initialization start a fresh log file retain 20 previous log files.
    Use logger with custom formatter without automatic newline appended.
    """
    def __init__(self, logdir: str, name: str, verb: bool = False, rollover: bool = True):
        """
        rollover: start a fresh log file (rotating the existing one).
        Helper processes (e.g. certbot hook) must pass False so they do not
        rotate files out from under the main sslm-mgr process.
        """
        self.verb = verb

        #
        # make logdir
        #
        logdir_path = Path(logdir)
        if not make_dir_path(logdir_path):
            Msg.msg(f'Error creating log dir {logdir}\n', fg='red')

        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False

        #
        # avoid duplicate handlers if already setup
        #
        if self.logger.handlers:
            return

        #
        # always start fresh on each run - keep 20 previous files.
        # - suppress newlines being added
        #
        log_path = logdir_path / name

        handler = RotatingFileHandler(str(log_path), maxBytes=0, backupCount=20, encoding='utf-8')
        handler.terminator = ""
        handler.setFormatter(NewLineFormatter())

        #
        # roll any non-empty logs to start fresh
        #
        if rollover and log_path.exists() and log_path.stat().st_size > 0:
            handler.doRollover()

        self.logger.addHandler(handler)

    def write(self, txt: str | list[str], adash: bool = False, bdash: bool = False, verb: bool = False):
        """
        Share logging and messaging method
        Every message is logged to file and optionally to stdout
        :paraam verb: a 'verb' message is only logged/displayed if self.verb also true
        """
        if verb and not self.verb:
            return

        if not txt:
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
            self.logger.info(lead + dashes)

        for item in txt_list:
            self.logger.info(item)

        if bdash:
            self.logger.info(lead + dashes)

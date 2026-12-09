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
# pylint: disable=global-statement
# pylint: disable=too-many-arguments, too-many-positional-arguments
# pylint: disable=duplicate-code
import os
from enum import Enum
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
        self.prefix_fmt: logging.Formatter = logging.Formatter("%(asctime)s ", datefmt=datefmt)
        self.msg_fmt: logging.Formatter = logging.Formatter("%(message)s", datefmt=datefmt)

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
    Each run gets a fresh log file and 20 previous log files are retained.
    """
    def __init__(self, logdir: str, name: str):
        self.log_path = os.path.join(logdir, name)
        self.verb = False

        #
        # make logdir
        #
        if not os.path.isdir(logdir) and not make_dir_path(logdir):
            Msg.msg(f'Error creating log dir {logdir}\n', fg='red')

        #
        # format
        #
        # log_fmt = '%(asctime)s %(message)s'
        # formatter = logging.Formatter(fmt=log_fmt, datefmt=dt_fmt)
        #
        dt_fmt = '%Y-%m-%d %H:%M:%S '

        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False

        #
        # avoid duplicate handlers if already setup
        #
        if self.logger.handlers:
            return

        #
        # always start fresh on each run - keep more log files.
        # - suppress newlines being added
        #
        handler = RotatingFileHandler(self.log_path, maxBytes=0, backupCount=20, encoding='utf-8')
        handler.terminator = ""
        handler.setFormatter(NewLineFormatter(datefmt=dt_fmt))

        #
        # roll any non-empty logs to start fresh
        #
        if os.path.exists(self.log_path) and os.path.getsize(self.log_path) > 0:
            handler.doRollover()

        self.logger.addHandler(handler)

    def set_verb(self, verb: bool):
        """
        set verbose flag state
        """
        self.verb = verb

    def log_msg(self, txt: str | list[str],
                fg: str = '',
                bold: bool = False,
                adash: bool = False,
                bdash: bool = False,
                verb: bool = False,
                to_stdout: bool = False,
                ):
        """
        Share logging and messaging method
        Every message is logged to file and optionally to stdout
        :paraam verb: a 'verb' message is only logged/displayed if self.verb also true
        """
        if verb and not self.verb:
            return

        if not txt:
            return

        level: int = 1 if verb else 0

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
            if to_stdout:
                Msg.msg(lead + dashes, fg=fg, bold=bold, level=level)

        for item in txt_list:
            self.logger.info(item)
            if to_stdout:
                Msg.msg(item, fg=fg, bold=bold, level=level)

        if bdash:
            self.logger.info(lead + dashes)
            if to_stdout:
                Msg.msg(lead + dashes, fg=fg, bold=bold, level=level)

    def logfile(self):
        """
        Return log file path.
        """
        return self.log_path


# --------------------------------
#     PUBLIC
#
class LogZone(Enum):
    """
    Way to request which log file is written.
    Better than passing around functions.
    """
    GENERAL = 0
    CERTBOT = 1


class Log:
    """
    Handle all logging
    """
    _zone: LogZone = LogZone.GENERAL
    _general: FileLog
    _certbot: FileLog
    _log: FileLog
    _initialized: bool = False

    @staticmethod
    def initialize(logdir: str, zone: LogZone = LogZone.GENERAL):
        if not Log._initialized:
            Log._general = FileLog(logdir, 'sslm')
            Log._certbot = FileLog(logdir, 'cbot')
            Log._initialized = True
            Log.set_zone(zone)

    @staticmethod
    def set_zone(zone: LogZone):
        Log._zone = zone
        if Log._zone == LogZone.CERTBOT:
            Log._log = Log._certbot
        else:
            Log._log = Log._general

    @staticmethod
    def is_initialized():
        return Log._initialized

    @staticmethod
    def log(txt: str | list[str], adash: bool = False, bdash: bool = False):
        if Log._initialized:
            Log._log.log_msg(txt, adash=adash, bdash=bdash)

    @staticmethod
    def logv(txt: str | list[str], adash: bool = False, bdash: bool = False):
        if Log._initialized:
            Log._log.log_msg(txt, adash=adash, bdash=bdash, verb=True)

    @staticmethod
    def logs(txt: str | list[str], fg: str = '', bold: bool = False, adash: bool = False, bdash: bool = False):
        if Log._initialized:
            Log._log.log_msg(txt, fg=fg, bold=bold, adash=adash, bdash=bdash, to_stdout=True)

    @staticmethod
    def logsv(txt: str | list[str], fg: str = '', bold: bool = False, adash: bool = False, bdash: bool = False):
        if Log._initialized:
            Log._log.log_msg(txt, fg=fg, bold=bold, adash=adash, bdash=bdash, to_stdout=True, verb=True)

    @staticmethod
    def set_verb(verb: bool):
        if Log._initialized:
            Log._log.set_verb(verb)

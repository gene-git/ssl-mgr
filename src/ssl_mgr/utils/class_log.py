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
from enum import Enum

from .text import Msg
from .log_file import FileLog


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
    Two separate logs 1 for certbot and one for everything else set
    by the zone.

    File logs are always invoked (provided they have been initialized)
    Provides convenience methods which log to file and msg to stdout
    - logs(), logsv()

    NB:
        Msg.initialize() should be called first before using Log when
        setting style option (e.g. html)

    Usage:
        App should set Msg.initilize() and Log.initialize()
    """
    _zone: LogZone = LogZone.GENERAL
    _general: FileLog
    _certbot: FileLog
    _log: FileLog
    _initialized: bool = False

    @staticmethod
    def initialize(logdir: str, zone: LogZone = LogZone.GENERAL, verb: bool = False,
                   rollover: bool = True):
        """
        rollover=False is used by the certbot hook processes so they append
        to the logs of the running sslm-mgr instead of rotating them.
        """
        if not Log._initialized:
            Log._general = FileLog(logdir, 'sslm', verb=verb, rollover=rollover)
            Log._certbot = FileLog(logdir, 'cbot', verb=verb, rollover=rollover)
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
            Log._log.write(txt, adash=adash, bdash=bdash)

    @staticmethod
    def logv(txt: str | list[str], adash: bool = False, bdash: bool = False):
        if Log._initialized:
            Log._log.write(txt, adash=adash, bdash=bdash, verb=True)

    @staticmethod
    def logs(txt: str | list[str], fg: str = '', bold: bool = False, adash: bool = False, bdash: bool = False):

        Msg.msg(txt, fg=fg, bold=bold, adash=adash, bdash=bdash, level=0)

        if Log._initialized:
            Log._log.write(txt, adash=adash, bdash=bdash)

    @staticmethod
    def logsv(txt: str | list[str], fg: str = '', bold: bool = False, adash: bool = False, bdash: bool = False):

        Msg.msg(txt, fg=fg, bold=bold, adash=adash, bdash=bdash, level=1)

        if Log._initialized:
            Log._log.write(txt, adash=adash, bdash=bdash, verb=True)

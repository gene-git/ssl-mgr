# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
ssl-mgr application command line options

options:
 - Application works on one or more group-service pairs.
 - Doing multiples, allows a single DNS update which is more efficient.
 - group services pairs are passedon command line:
   group[:service1,service_2,...] group2[:...
   Services are required - special service 'ALL' means
   all available services will be processed

configs are ServiceConf files locatd in:
  <top_dir>/conf.d/<group>/<service>

"""
# pylint: disable=too-many-instance-attributes
# pylint: disable=too-few-public-methods
from typing import Any

from ssl_mgr.utils import Msg

from .class_cainfo import CAInfos
from .opts_parse import parse_options
from .conf_read import read_ssl_mgr_conf
from .dict_to_opts import dict_to_opts
from .dict_to_opts import dict_to_opts_overrides
from ._opts_data import SslOptsData
from .update_to_yaml import config_update_to_yaml


class SslOpts(SslOptsData):
    """
    input for ssl manger
     - config files + command line.
    Precedence: built-in defaults < config files < command line.
    """
    def __init__(self, called_from_certbot: bool = False):
        #
        # The certbot hook has its own command line, so
        # we skip command line parsing when called from certbot
        #
        super().__init__()
        self.called_from_certbot: bool = called_from_certbot
        self.conf_grps_svcs: dict[str, list[str]] = {}

        #
        # Command line: only contains options actually given
        #
        opt_dict: dict[str, Any] = {}
        msg_settings: tuple[str, bool] = ('', False)
        if not called_from_certbot:
            opt_dict = parse_options()

            #
            # Install options before reading configs so
            # style/verb and config update are available.
            #
            dict_to_opts(self, opt_dict)
            Msg.initialize(style=self.style, verb=self.verb)
            msg_settings = (self.style, self.verb)

            if self.config_update:
                # update configs before reading the files
                Msg.msg('Config Update\n', fg='dark_goldenrod')
                if not config_update_to_yaml(self.conf_dir):
                    self.okay = False
                    return
        else:
            Msg.initialize(style='ascii', verb=0)

        self.ca_infos = CAInfos(self.top_dir)

        conf_dict = read_ssl_mgr_conf(self)
        dict_to_opts(self, conf_dict)

        #
        # Keep copy of config groups/services BEFORE command line overrides
        # - tlsa needs union of config + command line services
        #
        self.conf_grps_svcs = dict(self.grps_svcs)

        #
        # command line overrides config
        #
        if not called_from_certbot:
            dict_to_opts_overrides(self, opt_dict)
            if msg_settings != (self.style, self.verb):
                Msg.initialize(style=self.style, verb=self.verb)

        #
        # If test mode - then append ".test" to prod_cert_dir
        #
        if self.test:
            self.prod_cert_dir += '.test'

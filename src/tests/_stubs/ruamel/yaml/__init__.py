"""Test-only stand-in for ruamel.yaml (used only if the real package is missing)."""
import yaml as _pyyaml

YAMLError = _pyyaml.YAMLError


class YAML:
    def __init__(self, typ=None, pure=False):
        self.explicit_start = False
        self.default_flow_style = False

    def indent(self, mapping=2, sequence=4, offset=2):
        pass

    def load(self, data):
        return _pyyaml.safe_load(data)

    def dump(self, data, stream):
        stream.write(_pyyaml.safe_dump(data, explicit_start=self.explicit_start,
                                       default_flow_style=self.default_flow_style, sort_keys=False))

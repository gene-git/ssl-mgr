"""Test-only stand-in for rich.console: strips markup and writes plain text."""
import re
import sys

_TAG = re.compile(r'(?<!\\)\[/?[a-zA-Z#@][^\[\]]*\]')


class Console:
    def __init__(self, file=None, **kwargs):
        self.file = file
        self._rec = []

    def print(self, content, end='\n'):
        txt = _TAG.sub('', content).replace('\\[', '[') + end
        self._rec.append(txt)
        (self.file or sys.stdout).write(txt)

    def export_html(self, theme=None):
        return '<html><body><pre>' + ''.join(self._rec) + '</pre></body></html>'

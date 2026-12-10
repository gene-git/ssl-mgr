.. _cron:


=====================
HTML Output With Cron
=====================

When ssl-mgr tools are run, by default, they output unicode if stdout is a tty
and ascii if not. This can be controlled with *--style* option which may be set
to any of

- unicode
- ascii.color
- ascii
- html

Both cronie and fcrontab can email the output, which by default is ascii since 
stdout in that context is not a tty. By using *html* style this can be changed
to have a similar appearance to how the output appears when run in a terminal.

To get html formatted output from cron use a crontab file along these lines::

    CONTENT_TYPE="text/html; charset=utf-8"
    30 14 * * * root /usr/bin/sslm-mgr --style html -renew
    30 17 * * * root /usr/bin/sslm-mgr --style html -roll
    CONTENT_TYPE="text/plain; charset=utf-8"


The second CONTENT_TYPE may be required if there are additional jobs
in the same cron file whose output is in ascii.

This can be helpful since colored output can be useful in helping to quickly
focus on key information.

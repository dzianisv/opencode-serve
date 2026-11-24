#!/usr/bin/env python3
"""Read pending customer conversations; never create a port-forward."""
import contextlib
import io
import sys

import chatwoot_support_digest as digest


def no_forward():
    raise RuntimeError('Chatwoot endpoint unreachable; port-forward not started')


digest.port_forward = no_forward
sys.argv.append('--awaiting')
capture = io.StringIO()
try:
    with contextlib.redirect_stdout(capture):
        digest.main()
    for line in capture.getvalue().splitlines():
        if line == 'CHATWOOT_REACHABLE yes':
            continue
        if line.startswith(('CHATWOOT_REACHABLE no', 'CHATWOOT_TOKEN missing', 'CHATWOOT_API_ERROR')):
            print('SUPPORT ERROR: ' + line)
        else:
            print(line)
except Exception as exc:
    print('SUPPORT ERROR: Chatwoot monitor ' + type(exc).__name__)

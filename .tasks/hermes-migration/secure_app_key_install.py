#!/usr/bin/env python3
"""Install one key through Python data stdin, never through shell script stdin."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import stat
import subprocess
import uuid

ROLES = ('software-engineer', 'reviewer', 'vibesoftwareengineer')
REMOTE = r'''
import hashlib,json,os,pathlib,re,stat,subprocess,sys,tempfile
def run():
    target=pathlib.Path(sys.argv[1]); expected=sys.argv[2]
    home=pathlib.Path('/home/engineer')
    allowed={home/'.config/openclaw/github-apps'/r/'private-key.pem' for r in ('software-engineer','reviewer','vibesoftwareengineer')}
    fixture=target.parent==home/'.local/state/hermes-migration' and re.fullmatch(r'secure-transfer-fixture-[a-f0-9]{32}\.pem',target.name)
    if os.getuid()!=1002 or target not in allowed and not fixture:raise ValueError()
    if not re.fullmatch('[a-f0-9]{64}',expected):raise ValueError()
    for p in (target,*target.parents):
        if p.is_symlink():raise ValueError()
        if p==home:break
    data=sys.stdin.buffer.read(65537)
    if len(data)>65536 or not data.startswith(b'-----BEGIN ') or b'PRIVATE KEY-----' not in data:raise ValueError()
    result=subprocess.run(['/usr/bin/openssl','pkey','-pubout','-outform','DER'],input=data,capture_output=True,timeout=15)
    if result.returncode or hashlib.sha256(result.stdout).hexdigest()!=expected:raise ValueError()
    target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    if target.parent.stat().st_uid!=1002:raise ValueError()
    if not fixture:target.parent.chmod(0o700)
    existed=target.exists()
    if existed:
        s=target.lstat()
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=1002 or stat.S_IMODE(s.st_mode)!=0o600 or target.read_bytes()!=data:raise ValueError()
    else:
        fd,tmp=tempfile.mkstemp(prefix='.key-install-',dir=target.parent)
        try:
            with os.fdopen(fd,'wb') as out:
                os.fchmod(out.fileno(),0o600);out.write(data);out.flush();os.fsync(out.fileno())
            os.link(tmp,target,follow_symlinks=False)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
    if target.read_bytes()!=data:raise ValueError()
    if fixture:target.unlink()
    print(json.dumps({'path':str(target),'public_sha256':expected,'mode':'0600','verified':True,'fixture_removed':bool(fixture),'already_present':existed}))
try:run()
except BaseException:
    print('secure key install failed; details suppressed',file=sys.stderr);sys.exit(1)
'''


def public_hash(data):
    result = subprocess.run(['/usr/bin/openssl', 'pkey', '-pubout', '-outform', 'DER'],
                            input=data, capture_output=True, timeout=15)
    if result.returncode:
        raise RuntimeError('Private key validation failed; details suppressed')
    return hashlib.sha256(result.stdout).hexdigest()


def transfer(data, target, expected, fixture=False):
    command = ' '.join(shlex.quote(x) for x in
                       ['python3', '-I', '-S', '-c', REMOTE, target, expected])
    # Program is a fixed -c argument. The secret is exclusively process data stdin.
    result = subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
                             '-o', 'ConnectTimeout=15', 'engineer@dev-1', command],
                            input=data, capture_output=True, timeout=45)
    if result.returncode:
        raise RuntimeError('Key transfer failed; all remote output suppressed')
    try:
        receipt = json.loads(result.stdout)
    except (ValueError, UnicodeError):
        raise RuntimeError('Key transfer returned an invalid receipt; output suppressed') from None
    if (not isinstance(receipt, dict) or receipt.get('path') != target or
            receipt.get('public_sha256') != expected or receipt.get('verified') is not True or
            receipt.get('mode') != '0600' or receipt.get('fixture_removed') is not fixture):
        raise RuntimeError('Key transfer receipt did not match; output suppressed')
    return {key: receipt[key] for key in ('path', 'public_sha256', 'mode', 'verified', 'fixture_removed')}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--self-test', action='store_true')
    parser.add_argument('--role', choices=ROLES)
    parser.add_argument('--key-file', type=Path)
    parser.add_argument('--expected-public-sha256')
    args = parser.parse_args()
    if args.self_test:
        result = subprocess.run(['/usr/bin/openssl', 'genpkey', '-algorithm', 'RSA',
                                 '-pkeyopt', 'rsa_keygen_bits:2048'], capture_output=True, timeout=30)
        if result.returncode:
            raise RuntimeError('Fixture generation failed; outputs suppressed')
        data = result.stdout
        target = '/home/engineer/.local/state/hermes-migration/secure-transfer-fixture-' + uuid.uuid4().hex + '.pem'
        receipt = transfer(data, target, public_hash(data), fixture=True)
        print('secure_stdin_fixture_passed=' + str(receipt['verified']).lower() + ' fixture_removed=true')
        return
    if not args.role or not args.key_file or not args.expected_public_sha256:
        parser.error('requires role, private key file and expected public fingerprint')
    info = args.key_file.lstat()
    if (not stat.S_ISREG(info.st_mode) or args.key_file.is_symlink() or
            info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o600):
        raise RuntimeError('Local key file must be an owner-private regular file')
    data = args.key_file.read_bytes()
    if public_hash(data) != args.expected_public_sha256:
        raise RuntimeError('Local key public fingerprint mismatch')
    target = '/home/engineer/.config/openclaw/github-apps/' + args.role + '/private-key.pem'
    print(json.dumps(transfer(data, target, args.expected_public_sha256)))


if __name__ == '__main__':
    try:
        main()
    except Exception:
        raise SystemExit('Secure App key installation failed; secret-bearing diagnostics suppressed')

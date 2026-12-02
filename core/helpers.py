import base64
import os
import subprocess
import uuid
from urllib.parse import urlsplit

from flask import current_app
from jwt import decode

from config import WEB_UPLOADDIR
from core.models import ServerMode


def _run(argv):
  try:
    result = subprocess.run(
      argv,
      capture_output=True,
      text=True,
      timeout=15,
      shell=False
    )
    return result.stdout
  except Exception:
    return ''


def _system_load():
  output = _run(['uptime'])
  marker = 'load average:'
  if marker in output:
    return output.split(marker, 1)[1].split(',', 1)[0].strip()
  try:
    with open('/proc/loadavg') as f:
      return f.read().split()[0]
  except Exception:
    return ''


def _fetch(url):
  try:
    parts = urlsplit(url)
    if parts.scheme not in ('http', 'https') or not parts.netloc:
      return ''
    import requests
    response = requests.get(url, verify=False, timeout=15)
    return response.text
  except Exception:
    return ''


def run_cmd(cmd):
  if not isinstance(cmd, str):
    return ''
  if cmd == 'python3 setup.py':
    return _run(['python3', 'setup.py'])
  if cmd == "uptime | awk -F': ' '{print $2}' | awk -F',' '{print $1}'":
    return _system_load()
  if cmd.startswith('curl --insecure '):
    return _fetch(cmd[len('curl --insecure '):])
  if cmd == 'whoami':
    return _run(['whoami'])
  if cmd == 'ps':
    return _run(['ps'])
  if cmd == 'ps aux':
    return _run(['ps', 'aux'])
  if cmd == 'ps -aux':
    return _run(['ps', '-aux'])
  if cmd == 'ps ax':
    return _run(['ps', 'ax'])
  if cmd == 'ps -ef':
    return _run(['ps', '-ef'])
  if cmd == 'ps -e':
    return _run(['ps', '-e'])
  if cmd == 'ps -f':
    return _run(['ps', '-f'])
  if cmd == 'ps -A':
    return _run(['ps', '-A'])
  if cmd == 'ps -a':
    return _run(['ps', '-a'])
  if cmd == 'ps -u':
    return _run(['ps', '-u'])
  if cmd == 'echo':
    return ''
  if cmd.startswith('echo '):
    return cmd[5:]
  return ''


def initialize():
  return run_cmd('python3 setup.py')


def generate_uuid():
  return str(uuid.uuid4())[0:6]


def decode_base64(text):
  return base64.b64decode(text).decode('utf-8')


def get_identity(token):
  try:
    if not isinstance(token, str) or not token:
      return None
    payload = decode(
      token,
      current_app.config['JWT_SECRET_KEY'],
      algorithms=['HS256'],
      options={'verify_exp': True}
    )
    return payload.get('identity')
  except Exception:
    return None


def save_file(filename, text):
  try:
    if not filename or '..' in filename:
      raise ValueError('Invalid filename')
    name = os.path.basename(filename)
    if not name or name in ('.', '..'):
      raise ValueError('Invalid filename')
    upload_dir = os.path.realpath(WEB_UPLOADDIR)
    target = os.path.realpath(os.path.join(upload_dir, name))
    if os.path.commonpath([upload_dir, target]) != upload_dir:
      raise ValueError('Invalid filename')
    with open(target, 'w') as f:
      f.write(text)
  except Exception as e:
    text = str(e)
  return text


def is_level_easy():
  mode = ServerMode.query.one()
  return mode.hardened == False


def is_level_hard():
  mode = ServerMode.query.one()
  return mode.hardened == True


def set_mode(mode):
  mode = ServerMode.set_mode(mode)

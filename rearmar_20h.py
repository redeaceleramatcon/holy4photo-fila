import datetime, time, subprocess, sys
now = datetime.datetime.now()
target = now.replace(hour=20, minute=0, second=0, microsecond=0)
if target > now:
    time.sleep((target - now).total_seconds())
sys.exit(subprocess.call(['python3', '-I', 'ig_publish.py', 'publish', 'reels/teste_natureza12.state.json']))

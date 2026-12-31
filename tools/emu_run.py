"""Like the skill's claude_session.py start, but looks for the next command every 2 ms instead of 50.   emu_run.py SESSION_DIR play.py ARGS..."""
import os, sys, time, types
sys.path.insert(0, os.path.expanduser("~/.claude/skills/flycast-ai/scripts"))
import claude_session as cs
from pathlib import Path
cs.time = types.SimpleNamespace(sleep=lambda s: time.sleep(min(s, 0.002)), monotonic=time.monotonic)
sys.exit(cs.start(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3:]))

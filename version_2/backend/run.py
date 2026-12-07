"""Local launcher. Prefer a venv; .deps supports this workspace's isolated dependency install."""
import sys
import os
from pathlib import Path
root = Path(__file__).resolve().parent
if (root / '.deps').exists(): sys.path.insert(0, str(root / '.deps'))
import uvicorn
if __name__ == '__main__':
    uvicorn.run('app.main:app', host='127.0.0.1', port=int(os.getenv('V2_PORT','8002')), access_log=False)

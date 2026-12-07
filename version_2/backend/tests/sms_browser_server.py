"""Only browser tests launch this server; OTPs remain in its stdout pipe."""
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '.deps'))
os.environ['V2_OTP_PROVIDER'] = 'development'
from app.main import create_app
import uvicorn
uvicorn.run(create_app(), host='127.0.0.1', port=int(sys.argv[1]), access_log=False)

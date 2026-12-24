"""Start the local browser interface with python run_local.py."""
import os

import uvicorn

if __name__ == "__main__":
    os.environ["LOCAL_BROWSER"] = "1"
    uvicorn.run("app.main:app", host="127.0.0.1", port=8019, proxy_headers=False)

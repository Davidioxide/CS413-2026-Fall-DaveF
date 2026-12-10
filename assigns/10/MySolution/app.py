"""Development entry point. Run with: python app.py"""

import os
from dbservice import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host=os.environ.get("APP_HOST", "127.0.0.1"), port=int(os.environ.get("APP_PORT", "5000")), threaded=True)

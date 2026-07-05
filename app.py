import os
from backend.app import create_app
from dotenv import load_dotenv

load_dotenv()  # Must run before anything reads os.getenv() for API keys

from backend.app import create_app

app = create_app()

if __name__ == "__main__":
    # Load configuration from environment variables with fallback defaults
    debug_mode = os.getenv("FLASK_DEBUG", "True").lower() in ("true", "1", "yes")
    port = int(os.getenv("FLASK_PORT", 5000))
    host = os.getenv("FLASK_HOST", "127.0.0.1")
    
    print(f"Starting ResumeIQ v2 server at http://{host}:{port} (debug={debug_mode})")
    app.run(host=host, port=port, debug=debug_mode)

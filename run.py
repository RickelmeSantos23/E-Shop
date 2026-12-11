import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    # Ative FLASK_DEBUG=true somente no ambiente local de desenvolvimento.
    debug_mode = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.run(debug=debug_mode)

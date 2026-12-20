import config
from app import create_app

def main():
    app = create_app()
    app.run(host="0.0.0.0", port=config.APP_PORT)

if __name__ == "__main__":
    main()

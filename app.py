from flask import Flask
import os

app = Flask(__name__)

@app.route("/")
def home():
    return """
    <html>
        <head><title>My Termux App</title></head>
        <body style="font-family: sans-serif; text-align: center; padding: 50px;">
            <h1>Hello from Termux to Render! 🚀</h1>
            <p>Your web app is live.</p>
        </body>
    </html>
    """

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)

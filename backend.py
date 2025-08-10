from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from openai import OpenAI
import os
from dotenv import load_dotenv
import fitz  # PyMuPDF for PDF reading
from werkzeug.utils import secure_filename

load_dotenv()

app = Flask(__name__)
CORS(app)

client = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
    default_headers={
        "Referer": "http://localhost:5000",
        "X-Title": "Document Query Assistant"
    }
)

# Store PDF content globally after upload
uploaded_document = None

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/upload", methods=["POST"])
def upload():
    global uploaded_document
    file = request.files["file"]
    if not file:
        return jsonify({"error": "No file uploaded"}), 400

    filename = secure_filename(file.filename)
    filepath = os.path.join("uploads", filename)
    file.save(filepath)

    try:
        # Read PDF content
        doc = fitz.open(filepath)
        text = ""
        for page in doc:
            text += page.get_text()
        doc.close()

        # Save the document text globally
        uploaded_document = text

        # Clean up the uploaded file
        os.remove(filepath)

        return jsonify({"message": "File uploaded successfully. You can now ask questions about the content."})

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/ask", methods=["POST"])
def ask():
    global uploaded_document
    user_query = request.json.get("query")

    if not uploaded_document:
        return jsonify({"error": "No document uploaded"}), 400

    if not user_query:
        return jsonify({"error": "No query provided"}), 400

    # Process the user query with the document content
    prompt = f"""
You are a helpful assistant. You have access to the following document. Answer the user's query as accurately as possible based on the content of the document:

Document:
\"\"\"{uploaded_document[:8000]}\"\"\"  # Limit for API if needed

User Query: {user_query}
Answer:
"""
    try:
        response = client.chat.completions.create(
            model="meta-llama/llama-3.1-405b-instruct:free",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.5
        )

        result = response.choices[0].message.content
        return jsonify({"answer": result})

    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    os.makedirs("uploads", exist_ok=True)
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))

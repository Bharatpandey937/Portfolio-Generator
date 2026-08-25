import os
import json
import base64
from pathlib import Path
from flask import Flask, request, render_template
from dotenv import load_dotenv
from google import genai
from google.genai import errors
import PyPDF2

# Load environment variables locally if .env exists
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent

app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "templates"),
    static_folder=str(BASE_DIR / "static"),
)

def get_gemini_client():
    api_key = os.getenv("gemini_api_key") or os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError(
            "Gemini API key is not configured. Please add 'gemini_api_key' or 'GEMINI_API_KEY' in Vercel Project Settings -> Environment Variables."
        )
    return genai.Client(api_key=api_key)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        return "No file uploaded. Please select a resume file.", 400

    file = request.files["file"]
    filename = (file.filename or "").lower()

    if not filename:
        return "No file selected. Please choose a file to upload.", 400

    data = ""
    try:
        if filename.endswith(".pdf"):
            pdf_reader = PyPDF2.PdfReader(file)
            for page in pdf_reader.pages:
                extracted = page.extract_text()
                if extracted:
                    data += extracted + "\n"
        elif filename.endswith((".png", ".jpg", ".jpeg")):
            file_bytes = file.read()
            encoded_image = base64.standard_b64encode(file_bytes).decode("utf-8")
            media_type = "image/jpeg" if filename.endswith((".jpg", ".jpeg")) else "image/png"
            client = get_gemini_client()
            prompt = (
                "Extract all text from this resume/screenshot image and return it as plain text. "
                "Include all visible information like name, headline, skills, experience, education, projects, and contact details."
            )
            response = client.models.generate_content(
                model="gemini-3.5-flash",
                contents=[
                    {"text": prompt},
                    {"inline_data": {"mime_type": media_type, "data": encoded_image}},
                ],
            )
            data = response.text or ""
        else:
            data = file.read().decode("utf-8", errors="ignore")

        if not data.strip():
            return "Could not extract text from the uploaded file. Please ensure the file contains readable text.", 400

    except Exception as e:
        print(f"Error reading file: {e}")
        return f"Error reading file: {e}", 400

    prompt = f"""
    Extract the resume information from the resume below.

    RESUME:
    {data}

    Return ONLY valid JSON.

    Use exactly this structure:

    {{
        "name": "",
        "headline": "",
        "professional_summary": "",
        "skills": [],
        "education": [
            {{
                "degree": "",
                "institution": "",
                "year": ""
            }}
        ],
        "experience": [
            {{
                "position": "",
                "company": "",
                "duration": "",
                "description": ""
            }}
        ],
        "projects": [
            {{
                "name": "",
                "description": "",
                "technologies": [],
                "link": ""
            }}
        ],
        "achievements": [
            {{
                "title": "",
                "description": ""
            }}
        ],
        "contact_and_links": {{
            "email": "",
            "phone": "",
            "linkedin": "",
            "github": "",
            "project_link": ""
        }}
    }}

    IMPORTANT RULES:
    1. Do not invent any information.
    2. Extract only information actually present in the resume.
    3. If information is missing, use an empty string "".
    4. If there are multiple skills, return multiple skills.
    5. If there are multiple education entries, return multiple objects.
    6. If there are multiple experiences, return multiple objects.
    7. If there are multiple projects, return multiple project objects.
    8. If there are multiple achievements, return multiple achievement objects.
    9. For every project, extract: project name, description, technologies, project link.
    10. Technologies must be an array.
    11. Return valid JSON only.
    """

    try:
        client = get_gemini_client()
        response = client.models.generate_content(
            model="gemini-3.5-flash",
            contents=prompt,
            config={
                "response_mime_type": "application/json"
            },
        )
        result = response.text
        portfolio_data = json.loads(result)
        
        return render_template("portfolio.html", **portfolio_data)

    except errors.ServerError as e:
        print("Gemini server error:", e)
        return "Gemini is temporarily unavailable. Please try again later.", 503

    except Exception as e:
        print("ERROR:", type(e).__name__, e)
        return f"Error: {type(e).__name__}: {e}", 500

if __name__ == "__main__":
    app.run(debug=True)

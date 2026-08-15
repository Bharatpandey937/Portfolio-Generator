
from flask import Flask, request,render_template

from dotenv import load_dotenv
from google import genai
from google.genai import errors
import os
import json
load_dotenv()

app=Flask(__name__)

api_key_studio=os.getenv("gemini_api_key")
client=genai.Client(api_key=api_key_studio)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/upload",methods=["POST"])
def upload():
    file=request.files["file"]
    
    data = file.read().decode("utf-8")
    print( "file is read succesfully and read")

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
    9. For every project, extract:
      - project name
     - description
      - technologies
      - project link if available
    10. Technologies must be an array.
    11. Never return an achievement as a plain string.
    12. Never return a project as a plain string.
    13. Return valid JSON only.
    """ 
    try:

        response = client.models.generate_content(
        model="gemini-3.5-flash",
        contents=prompt,
        config={
        "response_mime_type": "application/json"
        }
)
        result=response.text
        print("gemini_response\n",result)
        portfolio_data = json.loads(result)
        return render_template(
        "portfolio.html",
        **portfolio_data
        )
    except errors.ServerError as e:
        print("Gemini server error:", e)
        return "Gemini is temporarily unavailable. Please try again."

    except Exception as e:
        print("ERROR:", type(e).__name__, e)
        return f"Error: {type(e).__name__}: {e}", 500

if __name__ == "__main__":
    app.run(debug=True)
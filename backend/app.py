from flask import Flask, request, jsonify
from flask_cors import CORS
from youtube_transcript_api import YouTubeTranscriptApi
import fitz
from dotenv import load_dotenv
import os
from google import genai

# Load environment variables
load_dotenv()

# Initialize Gemini client
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# Initialize Flask app  ✅ THIS WAS MISSING
app = Flask(__name__)
CORS(app)

def get_summary(prompt):
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",

            contents=prompt
        )
        return response.text
    except Exception as e:
        print("Gemini Error:", e)
        return "Error generating summary"

@app.route('/summarize/text', methods=['POST'])
def summarize_text():
    data = request.get_json()
    text = data.get('text', '')
    prompt = f"Summarize the following text:\n{text}"
    summary = get_summary(prompt)
    return jsonify({'summary': summary})

@app.route('/summarize/pdf', methods=['POST'])
def summarize_pdf():
    if 'file' not in request.files:
        return jsonify({"error": "No PDF uploaded"}), 400

    file = request.files['file']
    doc = fitz.open(stream=file.read(), filetype="pdf")

    text = ""
    for page in doc:
        text += page.get_text()

    prompt = f"Summarize the following PDF content:\n{text}"
    summary = get_summary(prompt)
    return jsonify({'summary': summary})

from urllib.parse import urlparse, parse_qs
from youtube_transcript_api import (
    YouTubeTranscriptApi,
    TranscriptsDisabled,
    NoTranscriptFound
)

@app.route('/summarize/youtube', methods=['POST'])
def summarize_youtube():
    data = request.get_json()
    url = data.get('url', '')

    if not url:
        return jsonify({"error": "YouTube URL is required"}), 400

    try:
        # ✅ Robust video ID extraction
        if "youtu.be" in url:
            video_id = url.split("/")[-1]
        else:
            query = parse_qs(urlparse(url).query)
            video_id = query.get("v", [None])[0]

        if not video_id:
            return jsonify({"error": "Invalid YouTube URL"}), 400

        # ✅ Get transcript (English preferred)
        transcripts = YouTubeTranscriptApi(

        )
        transcript=transcripts.fetch(video_id)


        text = " ".join(t.text for t in transcript)

        prompt = f"Summarize this YouTube video transcript:\n{text}"
        summary = get_summary(prompt)

        return jsonify({"summary": summary})

    except (TranscriptsDisabled, NoTranscriptFound):
        return jsonify({"error": "No transcript available for this video"}), 400

    except Exception as e:
        print("YouTube Error:", e)
        return jsonify({"error": "Failed to summarize YouTube video"}), 500


if __name__ == '__main__':
    app.run(debug=True)

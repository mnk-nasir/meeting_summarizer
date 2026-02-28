from flask import Flask, render_template, request, jsonify
import os
import uuid
from werkzeug.utils import secure_filename
from meeting_summarizer import summarize_meeting

# Get absolute path for the directory where app.py is located
base_dir = os.path.dirname(os.path.abspath(__name__))
app = Flask(__name__, template_folder=os.path.join(base_dir, 'templates'), static_folder=os.path.join(base_dir, 'static'))

# Configure a temporary upload folder
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__name__)), 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
# Limit file size to 50MB
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024 

@app.route('/')
def index():
    """Render the main single-page application."""
    return render_template('index.html')

@app.route('/api/summarize', methods=['POST'])
def api_summarize():
    """API endpoint to generate meeting summaries with optional files."""
    
    # Optional: check if API key exists before attempting
    if not os.environ.get("GEMINI_API_KEY"):
        return jsonify({'error': 'GEMINI_API_KEY environment variable is not set on the server.'}), 500

    notes_text = request.form.get('notes', '')
    uploaded_files = request.files.getlist('files')
    
    saved_file_paths = []
    
    # Save files to temp directory
    if uploaded_files:
        for file in uploaded_files:
            if file and file.filename:
                # Assign a unique name to avoid conflicts
                filename = secure_filename(f"{uuid.uuid4()}_{file.filename}")
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                saved_file_paths.append(filepath)

    if not notes_text and not saved_file_paths:
         return jsonify({'error': 'No meeting notes or files provided.'}), 400
        
    try:
        # Generate summary
        summary = summarize_meeting(notes_text=notes_text, file_paths=saved_file_paths)
        
        if summary:
            return jsonify({'summary': summary})
        else:
            return jsonify({'error': 'Failed to generate summary. Please check server logs for details.'}), 500
    except Exception as e:
         return jsonify({'error': str(e)}), 500
    finally:
         # Clean up the local temporary files immediately
         for filepath in saved_file_paths:
             if os.path.exists(filepath):
                 try:
                     os.remove(filepath)
                 except Exception as e:
                     print(f"Error removing temp file {filepath}: {e}")

if __name__ == '__main__':
    # Run the Flask app on port 5000
    print("Starting Meeting Summarizer Web Server...")
    print("Ensure you have set the GEMINI_API_KEY environment variable.")
    app.run(debug=True, host='0.0.0.0', port=5000)

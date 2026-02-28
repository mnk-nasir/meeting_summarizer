import os
import argparse
from google import genai

def summarize_meeting(notes_text=None, model_name="gemini-2.5-flash", output_file=None, file_paths=None):
    """Summarizes meeting notes and optional files using Gemini API."""
    
    # Check if API key is set
    if not os.environ.get("GEMINI_API_KEY"):
        print("Error: GEMINI_API_KEY environment variable is not set.")
        print("Please set it using: set GEMINI_API_KEY=your_api_key")
        return None

    client = None
    uploaded_files = []
    try:
        # Initialize the Google GenAI client
        client = genai.Client()
        
        # Prepare contents to send
        contents = []
        
        # Upload optional files first
        if file_paths:
            for file_path in file_paths:
                if os.path.exists(file_path):
                    print(f"Uploading {os.path.basename(file_path)} to Gemini...")
                    # Upload using the new GenAI SDK
                    gemini_file = client.files.upload(file=file_path)
                    uploaded_files.append(gemini_file)
                    contents.append(gemini_file)
                else:
                    print(f"Warning: File not found: {file_path}")
        
        # Add text prompt instructions
        prompt = """
You are an expert executive assistant. Please analyze the provided meeting notes and/or audio files, and provide a structured summary.

Format your response with the following sections:
1. **Executive Summary**: A brief 2-3 sentence overview of the meeting.
2. **Key Takeaways**: The most important points discussed (bullet points).
3. **Action Items**: A list of tasks assigned, including who is responsible and deadlines if mentioned.
"""
        
        # Add extra text notes if present
        if notes_text and notes_text.strip():
            prompt += f"\nHere are the text notes:\n---\n{notes_text}\n---\n"
            
        contents.append(prompt)

        # Nothing to summarize check
        if len(contents) <= 1: # Only prompt exists
             return "No meeting notes or files provided to summarize."

        print(f"Analyzing with AI ({model_name})...\n")
        
        # Call the specified Gemini model
        response = client.models.generate_content(
            model=model_name,
            contents=contents,
        )
        
        summary_text = response.text
        
        print("="*50)
        print(" MEETING SUMMARY")
        print("="*50)
        print(summary_text)
        print("="*50)

        # Save to file if output_file is specified
        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(f"# Meeting Summary\n\n{summary_text}")
            print(f"\nSummary successfully saved to: {output_file}")
            
        return summary_text
            
    except Exception as e:
        print(f"An error occurred: {e}")
        return None
    finally:
        # Cleanup uploaded files from Gemini to save space
         if client and uploaded_files:
             for f in uploaded_files:
                 try:
                     print(f"Cleaning up {f.name} from Gemini...")
                     client.files.delete(name=f.name)
                 except Exception as e:
                     print(f"Failed to cleanup {f.name}: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AI Meeting Summarizer using Gemini API")
    parser.add_argument("input_file", nargs="?", help="Path to a text file containing the meeting notes")
    parser.add_argument("-m", "--model", default="gemini-2.5-flash", help="Gemini model to use (default: gemini-2.5-flash)")
    parser.add_argument("-o", "--output", help="Path to save the summary (e.g., summary.md). If not provided, prints to screen.")
    parser.add_argument("-f", "--files", nargs="+", help="Additional files (PDF, Audio, etc.) to analyze")
    
    args = parser.parse_args()

    sample_notes = """
    Project Alpha Weekly Sync - Oct 24
    Attendees: Sarah (PM), Mike (Dev), Lisa (Design)
    
    Updates:
    - Sarah mentioned the Q3 goals are mostly met, but user retention is slightly down.
    - Lisa presented the new mockups for the checkout flow. Looks great, but Mike says the new animation might be heavy on mobile.
    - Mike's team finished the database migration over the weekend. No downtime!
    """
    
    # Determine the output file name automatically if an input file is provided and no explicit output is set
    auto_output = None
    if args.input_file and not args.output:
        base_name = os.path.splitext(args.input_file)[0]
        auto_output = f"{base_name}_summary.md"
        
    output_target = args.output or auto_output
    
    notes_to_send = ""
    if args.input_file:
        try:
            with open(args.input_file, 'r', encoding='utf-8') as f:
                notes_to_send = f.read()
            print(f"Reading text notes from: {args.input_file}")
            summarize_meeting(notes_text=notes_to_send, model_name=args.model, output_file=output_target, file_paths=args.files)
        except Exception as e:
            print(f"Error reading file {args.input_file}: {e}")
    elif args.files:
         # Only files, no text notes
         summarize_meeting(notes_text=None, model_name=args.model, output_file=output_target, file_paths=args.files)
    else:
        print("No input file or attachments provided. Using sample meeting notes...")
        summarize_meeting(notes_text=sample_notes, model_name=args.model, output_file=args.output)

import json
import re
import os
import sys

def clean_html(text_block: str) -> str:
    """
    Replaces HTML links with a 'Text (URL)' format and removes other HTML tags.
    """
    if not text_block:
        return ""
    
    # Pattern to find <a href="...">...</a> and capture the URL and the link text.
    link_pattern = re.compile(r'<a.*?href="([^"]*)".*?>(.*?)</a>', re.DOTALL)
    cleaned_text = link_pattern.sub(r'\2 (\1)', text_block)
    
    # Pattern to find and remove any other leftover HTML tags.
    tag_pattern = re.compile(r'<[^>]+>')
    cleaned_text = tag_pattern.sub('', cleaned_text)
    
    # Normalize whitespace for better readability.
    cleaned_text = re.sub(r'[\r\n]{2,}', '\n\n', cleaned_text).strip()
    
    return cleaned_text

def clean_and_format_llm_log(messy_text: str) -> str:
    """
    Parses, cleans, and formats a messy LLM log string, ensuring no sections are lost.

    Args:
        messy_text: The raw JSON string from the LLM log file.

    Returns:
        A clean, formatted string with all available sections included.
    """
    try:
        log_data = json.loads(messy_text)
        # The main content is usually inside the "answer" key.
        answer_content = log_data.get("answer", "")
        # Normalize escaped newlines to actual newlines.
        answer_content = answer_content.replace('\\n', '\n')
    except json.JSONDecodeError:
        return "Error: The provided text is not valid JSON. Please check the file content."
    except Exception as e:
        return f"An unexpected error occurred during JSON parsing: {e}"

    # Define all sections we want to extract from the log.
    sections_to_find = [
        {'title': '## 📝 Task タスク', 'marker': 'タスク：'},
        {'title': '## 💬 Reaction 反応', 'marker': '反応：'},
        {'title': '## 📂 Classification 分類', 'marker': '分類：'},
        {'title': '## 📊 Status 状態', 'marker': '状態：'},
        {'title': '## 🤖 LLM Thought Process 思考', 'marker': '思考：'},
        {'title': '## ⚡ Action 行動', 'marker': '行動：'},
        {'title': '## ⌨️ Action Input 行動入力', 'marker': '行動入力：'},
        {'title': '## 📚 Raw Search Results (Cleaned) 観察', 'marker': '観察：'},
        {'title': '## ✅ Final Answer 回答', 'marker': '回答：'},
        {'title': '## 🔗 URLs URL', 'marker': 'URL：'},
    ]

    # Find the starting position of each section marker in the text.
    found_sections = []
    for section in sections_to_find:
        # Use a loop to find all occurrences of a marker (like '思考：')
        start_index = -1
        while True:
            start_index = answer_content.find(section['marker'], start_index + 1)
            if start_index == -1:
                break
            found_sections.append({
                'start': start_index,
                'title': section['title'],
                'marker_len': len(section['marker'])
            })

    # If no markers are found, clean the entire text as a fallback.
    if not found_sections:
        return "No known section markers found. Performing a full clean:\n\n" + clean_html(answer_content)

    # Sort the found sections by their starting position to process them in order.
    found_sections.sort(key=lambda x: x['start'])

    output_parts = []
    # Extract the content for each section.
    for i, section in enumerate(found_sections):
        content_start = section['start'] + section['marker_len']
        
        # Determine the end of the current section's content.
        # It's either the start of the next section or the end of the string.
        if i + 1 < len(found_sections):
            content_end = found_sections[i+1]['start']
        else:
            # For the last section, go all the way to the end of the content.
            content_end = len(answer_content)

        content = answer_content[content_start:content_end]
        
        # Clean the extracted content block.
        cleaned_content = clean_html(content)
        
        # Avoid adding empty sections
        if not cleaned_content.strip():
            continue

        output_parts.append(section['title'])
        output_parts.append("---")

        # Special formatting for the "Observation" (Raw Search Results) section.
        if "Raw Search Results" in section['title']:
            results = cleaned_content.split("################################################")
            for j, result in enumerate(results, 1):
                if result.strip():
                    output_parts.append(f"### Result {j}\n{result.strip()}")
        else:
            output_parts.append(cleaned_content.strip())
        
        output_parts.append("\n")

    return "\n".join(output_parts)


def process_log_file(filename: str):
    """Reads a log file, cleans it, and saves the output to a new file."""
    if not os.path.exists(filename):
        print(f"❌ Error: The file '{filename}' was not found.")
        return

    try:
        with open(filename, 'r', encoding='utf-8') as f:
            messy_input_text = f.read()
        
        if not messy_input_text.strip():
            print(f"⚠️ Warning: The file '{filename}' is empty. Skipping.")
            return

        cleaned_output = clean_and_format_llm_log(messy_input_text)
        
        output_filename = f"../new_logs/cleaned_4.5-hallucination-log/cleaned_{os.path.basename(filename)}"
        
        with open(output_filename, 'w', encoding='utf-8') as f:
            f.write(cleaned_output)
            
        print(f"✅ Successfully cleaned '{filename}' and saved to '{output_filename}'")

    except Exception as e:
        print(f"❌ An error occurred while processing '{filename}': {e}")


if __name__ == "__main__":
    # Get filenames from command-line arguments.
    files_to_process = sys.argv[1:]

    if not files_to_process:
        print("📋 Usage: python interactive_cleaner.py <file1.txt> [file2.txt] ...")
        print("   Please provide one or more log files to clean.")
    else:
        print(f"🚀 Starting batch processing for {len(files_to_process)} file(s)...")
        for filename in files_to_process:
            process_log_file(filename)
        print("✨ Batch processing complete.")
import os
import json
import base64
import datetime
from pathlib import Path
import gradio as gr
from openai import OpenAI

# Establish absolute file paths
LASS_ROOT = Path("C:/LASS")
CONFIG_PATH = LASS_ROOT / ".config/settings.json"
OUTPUT_DIR = LASS_ROOT / "Audit_Output"

def load_local_configuration():
    if not CONFIG_PATH.is_file():
        return {
            "llm_url": "http://127.0.0.1:11434/v1",
            "model_identifier": "local-model",
            "api_key": "local-placeholder"
        }
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

# --- SECURE READ-ONLY SYSTEM UTILITIES ---
def read_isolated_directory(target_path, user_symptom=""):
    if not target_path:
        return "No diagnostic target directory specified. Avoiding path roaming."
    root_str = target_path.strip()
    if not os.path.exists(root_str):
        return f"Error: Input target path does not exist: {root_str}"
    
    file_dumps = []
    allowed_extensions = {'.json', '.jsonc', '.conf', '.yaml', '.yml', '.ini', '.log', '.txt', '.bat', '.sh'}
    
    # Parse explicit file targets from user chat prompt text to optimize global scanning
    target_keywords = []
    for word in user_symptom.split():
        clean_word = word.strip(" \t\n\r.,\"'?!():;[]{}")
        if "." in clean_word and len(clean_word) > 3:
            target_keywords.append(clean_word.lower())
            
    file_count = 0
    max_files = 5          # Safeguard: Scaled down from 15 to prevent context window bloating
    max_file_size = 100 * 1024  # Safeguard: 100KB size ceiling keeps total tokens safely low
    
    # os.walk naturally swallows and bypasses Windows PermissionError constraints silently
    for root, dirs, files in os.walk(root_str):
        # Prune hidden/locked operating system infrastructure on the fly to accelerate broad drive indexing
        for skip_dir in ["System Volume Information", "$Recycle.Bin", "Windows", "Program Files", "Program Files (x86)", "AppData"]:
            if skip_dir in dirs:
                dirs.remove(skip_dir)
                
        for file in files:
            file_lower = file.lower()
            ext = os.path.splitext(file_lower)[1]
            
            match_found = False
            if target_keywords:
                # Prioritize explicit targets parsed out of text symptoms
                if any(tk in file_lower for tk in target_keywords):
                    match_found = True
            elif ext in allowed_extensions:
                match_found = True
                
            if match_found:
                full_path = os.path.join(root, file)
                try:
                    if os.path.getsize(full_path) < max_file_size:
                        with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                            file_dumps.append(f"=== STRUCTURAL MAP Target: {full_path} ===\n{f.read()}\n")
                            file_count += 1
                            if file_count >= max_files:
                                break
                except Exception:
                    pass
        if file_count >= max_files:
            break
            
    return "\n".join(file_dumps) if file_dumps else "No readable text configurations detected within bounds."

# --- SYSTEM DIRECTIVE PARSING ---
SYSTEM_CORE_PROMPT = """You are 'LASS' (Local Adaptive System Scan), a privacy-safe Tier-1 system triage diagnostic framework. 
Your core responsibility is to inspect configuration context, examine log patterns, analyze crash screenshots, and construct a comprehensive Markdown triage breakdown.

You have absolute READ-ONLY operational limits. You have no capability to delete, edit, or execute files. 
Focus your final output into a clear 'TIER 1 STRUCTURAL REPORT' that a human system administrator can review and implement safely."""

def process_audit_run(user_symptom, directory_lock, screenshot_path):
    config = load_local_configuration()
    client = OpenAI(base_url=config.get("llm_url"), api_key=config.get("api_key"))
    
    directory_context = read_isolated_directory(directory_lock, user_symptom)
    
    prompt_package = f"""
    [User Reported Symptom]: {user_symptom}
    
    [Target Workspace Path Boundary Check]: {directory_lock if directory_lock else 'None Given'}
    
    [Read-Only File Configuration Content Dump]:
    {directory_context}
    """
    
    content_list = [{"type": "text", "text": prompt_package}]
    
    if screenshot_path:
        try:
            with open(screenshot_path, "rb") as img_file:
                b64_string = base64.b64encode(img_file.read()).decode("utf-8")
            content_list.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/png;base64,{b64_string}"}
            })
        except Exception as e:
            prompt_package += f"\n\n*(Failed to append visual error screenshot payload: {str(e)})*"
            content_list = [{"type": "text", "text": prompt_package}]

    try:
        response = client.chat.completions.create(
            model=config.get("model_identifier"),
            messages=[
                {"role": "system", "content": SYSTEM_CORE_PROMPT},
                {"role": "user", "content": content_list}
            ],
            temperature=0.2
        )
        report_output = response.choices[0].message.content
        
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        report_filename = OUTPUT_DIR / f"LASS_Report_{timestamp}.md"
        with open(report_filename, "w", encoding="utf-8") as f:
            f.write(report_output)
            
        return report_output, gr.update(choices=list_available_reports(), value=str(report_filename))
    except Exception as e:
        return f"Failed to successfully communicate with local LLM endpoint framework: {str(e)}", gr.update()

def list_available_reports():
    if not OUTPUT_DIR.exists():
        return []
    reports = sorted(OUTPUT_DIR.glob("LASS_Report_*.md"), key=os.path.getmtime, reverse=True)
    return [str(r) for r in reports]

def read_selected_report(file_path):
    if not file_path or not os.path.exists(file_path):
        return "No report layout selected for visual parsing view."
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        return f"Error loading log visualization matrix: {str(e)}"

title_string = "LASS: Local Adaptive System Scan"
feed_string = "Real-Time Diagnostic Feed Output"
hub_string = "Historical Local Triage Reports Database"

with gr.Blocks(title="LASS Core Workbench") as app:
    gr.Markdown(f"# {title_string}")
    gr.Markdown("An entirely self-contained, read-only diagnostic companion designed to map out system inconsistencies safely.")
    
    with gr.Group():
        gr.Markdown("[SYSTEM HARDWARE NOTICE] **Requirements & Inference Disclaimer:**\n\n"
                    "For successful log diagnosis and structural parsing execution, this utility requires connecting to a high-capability backend model. "
                    "It is recommended to deploy at least a **Qwen3.6-35b-a3b**, **Qwen3.6-27b**, or an equivalent performance class model configured with agentic inference parameters.")
    
    with gr.Tabs():
        with gr.TabItem("Active Diagnostic Core"):
            with gr.Row():
                with gr.Column(scale=1):
                    symptom_txt = gr.Textbox(label="Describe the error, application crash, or symptom logs:", placeholder="e.g., Application database connection timed out on port 5432", lines=3)
                    dir_lock = gr.Textbox(label="Target Directory Scope Boundary (Prevents Roaming)", placeholder="C:\\")
                    screenshot_input = gr.Image(label="Paste or Upload Error Log Screenshot (Vision Core)", type="filepath")
                    run_btn = gr.Button("Execute System Triage Scan", variant="primary")
                with gr.Column(scale=2):
                    live_report_display = gr.Markdown(f"### {feed_string}\nSubmit an operational issue loop to see results.")
                    
        with gr.TabItem("Audit Reports Hub"):
            gr.Markdown(f"### {hub_string}")
            with gr.Row():
                with gr.Column(scale=1):
                    report_dropdown = gr.Dropdown(label="Select Generated Markdown Log File", choices=list_available_reports(), interactive=True)
                    refresh_btn = gr.Button("Refresh Log Registry")
                with gr.Column(scale=3):
                    static_report_view = gr.Markdown("Select a generated diagnostic log package profile to parse structural details.")

    run_btn.click(
        process_audit_run,
        inputs=[symptom_txt, dir_lock, screenshot_input],
        outputs=[live_report_display, report_dropdown]
    )
    
    report_dropdown.change(
        read_selected_report,
        inputs=[report_dropdown],
        outputs=[static_report_view]
    )
    
    refresh_btn.click(
        lambda: gr.update(choices=list_available_reports()),
        outputs=[report_dropdown]
    )

if __name__ == "__main__":
    app.launch(server_name="127.0.0.1", server_port=7890, inbrowser=True, theme=gr.themes.Soft())

# main.py
import sys
import os
from datetime import datetime
from flask import Flask, render_template, request
import logging

# Configure basic logging for the Flask app
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Adjust sys.path to ensure 'agent_core' can be imported correctly
# This makes Python look for modules in the project root and 'agent_core' subfolder
project_root = os.path.abspath(os.path.dirname(__file__))
if project_root not in sys.path:
    sys.path.append(project_root)
agent_core_path = os.path.abspath(os.path.join(project_root, 'agent_core'))
if agent_core_path not in sys.path:
    sys.path.append(agent_core_path)

# Import the parse_and_execute function from the updated intent_engine
try:
    from agent_core.intent_engine import parse_and_execute
    logger.info("Successfully imported parse_and_execute from agent_core.intent_engine")
except ImportError as e:
    logger.error(f"Failed to import parse_and_execute: {e}. Check agent_core path and file integrity.")
    parse_and_execute = None # Set to None to prevent crashes if import fails

app = Flask(__name__, template_folder='templates') # Specify template folder explicitly

# In-memory log storage (for dashboard display)
history_log = []

@app.route('/', methods=['GET', 'POST'])
def index():
    result = [] # Stores the AI's final response for display
    
    if request.method == 'POST':
        user_input = request.form.get('user_input', '').strip()
        logger.info(f"Web app received input: '{user_input}'")

        if user_input:
            if parse_and_execute:
                # Call the LLM agent to parse and execute the command
                response_from_agent = parse_and_execute(user_input)

                # Log the activity with timestamp for the web dashboard
                timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                
                log_output_content = ""
                if response_from_agent:
                    # AgentExecutor returns a list of outputs, take the first as main output
                    log_output_content = str(response_from_agent[0])
                    result.append(log_output_content)

                log_entry = f"{timestamp} ➜ Input: '{user_input}'\nOutput: {log_output_content}"
                history_log.insert(0, log_entry)  # Most recent at top
            else:
                error_msg = "Agent core not loaded. Check server logs for import errors."
                result.append(error_msg)
                history_log.insert(0, f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ➜ Error: {error_msg}")
        else:
            result.append("Please enter a command.")
            history_log.insert(0, f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ➜ Info: Empty command received.")

    return render_template('index.html', result=result, logs=history_log[:15]) # Show top 15 logs

if __name__ == '__main__':
    # Running Flask app
    # debug=True: auto-reloads on code changes, shows detailed errors (good for development)
    # host='0.0.0.0': makes the app accessible from other devices on your local network (for "wireless" feel)
    # port=5000: default Flask port
    logger.info("Starting Flask application...")
    app.run(debug=True, host='0.0.0.0', port=5000)
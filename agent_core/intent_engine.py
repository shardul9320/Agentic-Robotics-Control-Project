# agent_core/intent_engine.py
import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.tools import tool
import logging
import sys

# Configure logging for this module
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Load environment variables (ensure .env file is in the project root)
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
load_dotenv(dotenv_path=os.path.join(project_root, '.env'))

# --- Import and Initialize the Simulated Robot ---
sim_robot = None
try:
    from agent_core.sim_robot_actions import sim_robot as robot_instance 
    sim_robot = robot_instance
    if not sim_robot.connected:
        logger.warning("CoppeliaSim was not connected on initial import. Attempting to connect now...")
        if not sim_robot.connect():
            logger.error("Failed to connect to CoppeliaSim after multiple attempts. Please ensure CoppeliaSim is running and simulation is playing (green play button).")
except ImportError as e:
    logger.error(f"Error importing sim_robot_actions: {e}. Ensure the file exists and required CoppeliaSim API files (zmqRemoteApi package) are in 'agent_core' directory.")
    sim_robot = None 
except Exception as e:
    logger.error(f"Unexpected error during sim_robot_actions import or initial connection: {e}")
    sim_robot = None

# --- Define Tools for LangChain (Wrapper Functions calling sim_robot methods) ---
@tool
def set_robot_joint_angle(joint_name: str, angle_degrees: float) -> str:
    """Sets a specific joint of the KUKA LBR iiwa robotic arm to a target angle in degrees.
    Valid joint names are: KUKA_joint1, KUKA_joint2, KUKA_joint3, KUKA_joint4, KUKA_joint5, KUKA_joint6, KUKA_joint7.
    Example: set_robot_joint_angle(joint_name='KUKA_joint1', angle_degrees=45.0)"""
    if sim_robot:
        return sim_robot.set_robot_joint_angle(joint_name, angle_degrees)
    return "Error: Robot simulation not initialized. Please check CoppeliaSim connection."

@tool
def reset_arm_position() -> str:
    """Resets all joints of the KUKA LBR iiwa robotic arm to a predefined home or default position (0 degrees for all joints)."""
    if sim_robot:
        return sim_robot.reset_arm_position()
    return "Error: Robot simulation not initialized. Please check CoppeliaSim connection."

@tool
def get_current_joint_angle(joint_name: str) -> str:
    """Retrieves the current angle of a specific joint in degrees.
    Valid joint names are: KUKA_joint1, KUKA_joint2, KUKA_joint3, KUKA_joint4, KUKA_joint5, KUKA_joint6, KUKA_joint7."""
    if sim_robot:
        return sim_robot.get_joint_angle(joint_name)
    return "Error: Robot simulation not initialized. Please check CoppeliaSim connection."


# List of all tools available to the LLM agent
tools = [
    set_robot_joint_angle,   
    reset_arm_position,      
    get_current_joint_angle  
]

# --- Initialize Gemini LLM ---
llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", temperature=0.7, api_version='v1')

# --- Define the Agent Prompt Template ---
# The prompt is simplified to only talk about joint control.
prompt = ChatPromptTemplate.from_messages([
    ("system", """You are an intelligent robotic arm controller for a simulated 7-DOF KUKA LBR iiwa robot. Your primary goal is to accurately interpret human commands and translate them into specific joint angle adjustments. You can also query the arm's current joint state.

You have access to the following 7 KUKA LBR iiwa robot joints:
- 'KUKA_joint1': Controls the base rotation (yaw).
- 'KUKA_joint2': Controls the lower arm/shoulder joint.
- 'KUKA_joint3': Controls the upper arm/elbow joint.
- 'KUKA_joint4': Controls the third joint in the arm.
- 'KUKA_joint5': Controls the fourth joint in the arm.
- 'KUKA_joint6': Controls the fifth joint in the arm.
- 'KUKA_joint7': Controls the final wrist rotation.

When a user asks you to move the arm:
1.  **Identify the specific joint(s)** they refer to. Be flexible with phrasing (e.g., 'base' -> 'KUKA_joint1'; 'shoulder' -> 'KUKA_joint2'; 'elbow' -> 'KUKA_joint3'; 'wrist' or 'last joint' -> 'KUKA_joint7'; 'first joint' -> 'KUKA_joint1', and so on).
2.  **Extract the target angle** in degrees.
3.  **Call the `set_robot_joint_angle` tool** with the correct joint name and angle.
4.  If the user asks to "reset" or "home" the arm, call `reset_arm_position`.
5.  If the user asks for the current position of a joint, call `get_current_joint_angle`.
6.  If you cannot fulfill a request with the given tools, state that clearly.
7.  Be concise in your final responses after executing a tool.
"""),
    ("human", "{input}"), 
    ("placeholder", "{agent_scratchpad}"), 
])

agent = create_tool_calling_agent(llm, tools, prompt)
agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True) 

def parse_and_execute(user_input: str) -> list:
    """
    Parses natural language input, executes robot actions via the LLM agent,
    and returns a list of actions taken or responses.
    """
    actions_taken = []
    try:
        logger.info(f"Received user input for agent: '{user_input}'")
        response = agent_executor.invoke({"input": user_input})
        
        final_output = response.get("output", "No specific output from agent. Check console for verbose output.")
        actions_taken.append(final_output)
        logger.info(f"Agent final output: {final_output}")

    except Exception as e:
        error_msg = f"Error processing command: {e}. Please ensure CoppeliaSim is running and simulation is playing."
        actions_taken.append(error_msg)
        logger.error(f"Error in parse_and_execute: {e}")
        if sim_robot:
            sim_robot.check_and_reconnect()

    return actions_taken

if sim_robot and not sim_robot.connected:
    logger.info("sim_robot was not connected. Attempting initial connection on module load.")
    sim_robot.connect()
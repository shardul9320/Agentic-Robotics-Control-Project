Agentic AI for Intuitive Natural Language Control.

This project demonstrates a novel Agentic AI system that enables intuitive, natural language control over a simulated robotic arm. Using an LLM as its cognitive engine, the system interprets high-level human commands and translates them into precise, low-level robotic actions in real-time. This project serves as a proof-of-concept for the future of human-robot interaction in industrial and collaborative settings.

1. Project Overview
The core challenge addressed by this project is the complexity of traditional robotic control. We developed an Agentic AI that makes robot manipulation accessible to non-experts through a simple web-based interface. The system's key functionalities include:

Natural Language Understanding (NLU): The agent processes conversational commands like "Set KUKA_joint3 to 90 degrees."

Intelligent Tool Use: The LLM dynamically selects the correct robotic action from a predefined set of tools.

Real-time Control: The system sends real-time commands to a simulated 7-DOF KUKA LBR iiwa robotic arm.

State Perception: The agent can query the robot's state, such as current joint angles, and report back to the user.

High-Level Task Planning: The agent can perform complex, multi-step tasks like resetting all joints of the arm from a single command.

2. System Architecture
   
The project is built on a modular architecture that creates a closed-loop feedback mechanism.

User Interface: A simple Flask web app serves as the human-machine interface (HMI).

LLM Agent Core: The agent, orchestrated by LangChain, uses the Google Gemini API as its reasoning engine. It interprets natural language and invokes the correct Python functions (tools).

Robot Control Module: A Python module handles the low-level communication with the simulator.

Robotics Simulation: CoppeliaSim provides the virtual environment for the KUKA LBR iiwa robot.

Communication Protocol: The ZMQ Remote API is used for robust, real-time communication between Python and CoppeliaSim.

3. Getting Started
   
This guide assumes you have Python 3.10+ and CoppeliaSim Edu (v4.10+) installed.

3.1 Prerequisites

Python 3.10+ and Git installed on your system.

CoppeliaSim Edu installed.

A Google Gemini API key.

3.2 Installation

Clone the repository:

Bash

git clone https://github.com/shardul9320/Agentic-Robotics-Control-Project
cd your-repo-name
Create and activate a virtual environment:

Bash

python -m venv venv
. ./venv/Scripts/activate  # For Windows Git Bash
Install Python dependencies:

Bash

pip install -r requirements.txt
Copy CoppeliaSim API files:

Find the programming/zmqRemoteApi/clients/python folder in your CoppeliaSim installation.

Copy the src and zmqRemoteApi folders into your project's agent_core/ directory.

Set up your Gemini API key:

Create a file named .env in the root of your project.

Add your API key: GOOGLE_API_KEY='YOUR_API_KEY'

4. Usage and Demonstration
   
Open the CoppeliaSim scene:

Open kuka_iiwa_control.ttt in CoppeliaSim.

Ensure the robot is in a stable, upright pose.

Click the green "Play" button to start the simulation.

Run the Flask application:

Bash

python main.py
Open the web interface:

Navigate to http://127.0.0.1:5000/ in your browser.

Issue natural language commands:

"Set KUKA_joint3 to 90 degrees."

"What is the current angle of KUKA_joint1?"

"Reset the arm to its home position."

5. Results and Screenshots
   
The demonstration confirms the system's ability to:

Accurately parse natural language commands.

Invoke the correct robotic tools (set_robot_joint_angle, get_current_joint_angle, reset_arm_position).

Control the robot in real-time in the CoppeliaSim environment.

6. Future Work
   
This project serves as a foundation for more advanced research in Agentic AI and HRI. Potential extensions include:

Multimodal Perception: Integrating a vision-language model to allow the robot to respond to visual cues.

Advanced Planning: Implementing Inverse Kinematics to enable end-effector control (e.g., "Move the gripper to X, Y, Z").

Real-World Deployment: Adapting the framework to control a physical robot with robust safety protocols.

7. Repository Contents
   
main.py: The Flask web application.

agent_core/intent_engine.py: The LLM agent framework with tools and prompt.

agent_core/sim_robot_actions.py: The low-level robot control module.

templates/index.html: The web interface HTML.

requirements.txt: Python package dependencies.

.env: Your API key file (excluded from Git).
